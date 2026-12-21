# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Chunker (SPEC §8.2): IR -> chunks with section path, role and metadata.

Written on top of the IR, never with Docling's chunker (AGENTS.md §3.2). Chunk texts are built
from the renderer's pieces, so they show blocks exactly as the Markdown file does (D-019).

1. Walk the blocks keeping a heading stack -> `section_path`. The `title` is not in it. A
   heading without a level counts as level 2.
2. Every heading opens a section: the heading and the blocks up to the next heading. Blocks
   before the first heading form the `["_front"]` section (role `front_matter`).
3. A section is packed greedily at block boundaries: a block joins the current chunk while the
   chunk's final text stays within `max_tokens`. A paragraph that does not fit in a chunk of
   its own is split into sentences (`split_sentences`), which are packed the same way. A
   `table`, `formula` or `code` block is never split; any block or sentence that alone does
   not fit becomes a chunk of its own with `oversized: true`.
4. Every chunk's text starts with `## <section heading>`, continuation chunks included. The
   heading block is listed (in `block_ids`, `types` and `pages`) in the first chunk only.

Roles come from `block.meta["role"]` (task 6.3); if the IR has none yet they are computed on a
copy, so the caller's document is never changed.
"""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass, field

from caecilia_scribe.chunking.roles import DEFAULT_HEADING_LEVEL, assign_roles
from caecilia_scribe.chunking.tokens import count_tokens
from caecilia_scribe.models import Block, BlockType, Chunk, ChunkRole, ConvertOptions, Document
from caecilia_scribe.render.markdown import join_parts, render_paragraph, render_pieces

FRONT_SECTION = "_front"
HEADING_PREFIX = "## "
UNSPLITTABLE_TYPES = frozenset({"table", "formula", "code"})

_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"“(])")
# Words that end in "." without ending a sentence (compared case-insensitively).
ABBREVIATIONS = frozenset(
    {"dkk", "no", "hlm", "tbk", "dll", "dsb", "dr", "prof", "vol", "hal", "ed", "eds"}
)
_LAST_WORD = re.compile(r"([^\s(\[\"“]+)\.$")


def _ends_with_abbreviation(text: str) -> bool:
    if text.casefold().endswith("et al."):
        return True
    match = _LAST_WORD.search(text)
    if match is None:
        return False
    word = match.group(1)
    is_initial = len(word) == 1 and word.isupper()  # "J. Doe"
    return is_initial or word.casefold() in ABBREVIATIONS


def split_sentences(text: str) -> list[str]:
    """Split `text` at sentence ends (SPEC §8.2 regex), keeping common abbreviations whole."""
    sentences: list[str] = []
    start = 0
    for match in _SENTENCE_BREAK.finditer(text):
        if _ends_with_abbreviation(text[start : match.start()]):
            continue
        sentences.append(text[start : match.start()])
        start = match.end()
    sentences.append(text[start:])
    return [s for s in sentences if s.strip()]


@dataclass(frozen=True)
class _Unit:
    """Content that goes into a chunk whole: a rendered block, or one sentence of a paragraph."""

    blocks: tuple[Block, ...]
    markdown: str
    text: str = ""
    splittable: bool = False
    sentence_of: str | None = None  # paragraph id, for sentences


@dataclass
class _Section:
    path: list[str]
    role: ChunkRole
    heading: Block | None
    units: list[_Unit] = field(default_factory=list)


@dataclass
class _Draft:
    units: list[_Unit]
    oversized: bool = False


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _sections(doc: Document) -> list[_Section]:
    sections: list[_Section] = []
    stack: list[tuple[int, str]] = []
    for piece in render_pieces(doc):
        block = piece.block
        if block.type == "heading":
            level = block.level if block.level is not None else DEFAULT_HEADING_LEVEL
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, _one_line(block.text)))
            sections.append(_Section([t for _, t in stack], block.meta["role"], block))
            continue
        if not sections:
            sections.append(_Section([FRONT_SECTION], "front_matter", None))
        sections[-1].units.append(
            _Unit(
                blocks=piece.blocks,
                markdown=piece.markdown,
                text=piece.text,
                splittable=block.type == "paragraph",
            )
        )
    return sections


def _compose(head: str | None, units: list[_Unit]) -> str:
    parts: list[str] = [head] if head else []
    for i, unit in enumerate(units):
        if i > 0 and unit.sentence_of and unit.sentence_of == units[i - 1].sentence_of:
            parts[-1] = f"{parts[-1]} {unit.markdown}"  # sentences of one paragraph stay one
        else:
            parts.append(unit.markdown)
    return join_parts(parts)


def _sentence_units(unit: _Unit) -> list[_Unit]:
    paragraph = unit.blocks[0]
    return [
        _Unit(blocks=unit.blocks, markdown=render_paragraph(s), sentence_of=paragraph.id)
        for s in split_sentences(unit.text)
    ]


def _pack(section: _Section, head: str | None, opts: ConvertOptions) -> list[_Draft]:
    def fits(units: list[_Unit]) -> bool:
        return count_tokens(_compose(head, units), opts.tokenizer) <= opts.max_tokens

    drafts: list[_Draft] = []
    current: list[_Unit] = []
    queue = deque(section.units)
    while queue:
        unit = queue.popleft()
        if fits([*current, unit]):
            current.append(unit)
            continue
        if current:
            drafts.append(_Draft(current))
            current = []
        if fits([unit]):
            current = [unit]
        elif unit.splittable and len(sentences := _sentence_units(unit)) > 1:
            queue.extendleft(reversed(sentences))
        else:
            drafts.append(_Draft([unit], oversized=True))
    if current or not drafts:
        drafts.append(_Draft(current))
    return drafts


def _unique(values: list) -> list:  # noqa: ANN001 - keeps first occurrences, in order
    return list(dict.fromkeys(values))


def _chunk(
    section: _Section, head: str | None, draft: _Draft, first: bool, opts: ConvertOptions
) -> Chunk:
    blocks: list[Block] = [b for unit in draft.units for b in unit.blocks]
    if first and section.heading is not None:
        blocks.insert(0, section.heading)
    blocks = list({b.id: b for b in blocks}.values())  # a split paragraph is listed once
    pages = sorted({p for b in blocks for p in range(b.page, (b.page_end or b.page) + 1)})
    types: list[BlockType] = _unique([b.type for b in blocks])
    text = _compose(head, draft.units)
    return Chunk(
        chunk_id=0,
        section_path=section.path,
        role=section.role,
        pages=pages,
        types=types,
        tokens=count_tokens(text, opts.tokenizer),
        oversized=draft.oversized,
        block_ids=[b.id for b in blocks],
        text=text,
    )


def chunk_document(doc: Document, opts: ConvertOptions) -> list[Chunk]:
    """Cut the (postprocessed) IR into chunks (SPEC §8.2)."""
    if any("role" not in b.meta for b in doc.blocks):
        doc = doc.model_copy(deep=True)
        assign_roles(doc)
    chunks: list[Chunk] = []
    for section in _sections(doc):
        head = None
        if section.heading is not None:
            head = HEADING_PREFIX + _one_line(section.heading.text)
        for i, draft in enumerate(_pack(section, head, opts)):
            chunks.append(_chunk(section, head, draft, i == 0, opts))
    return [chunk.model_copy(update={"chunk_id": i}) for i, chunk in enumerate(chunks)]

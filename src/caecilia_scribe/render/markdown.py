# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""IR -> GitHub-flavoured Markdown (SPEC §7).

The renderer is pure: it reads the IR and returns text, never changing the document. Output
is deterministic: blocks are separated by exactly one blank line, lines end in "\\n", and the
text ends in exactly one newline.

`render_pieces()` renders each block on its own (a `Piece`); `render_markdown()` joins the
pieces into the document, and the chunker (SPEC §8) builds chunk texts from the same pieces, so
a chunk's text is exactly what the Markdown file shows for those blocks.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass

from caecilia_scribe._version import __version__
from caecilia_scribe.models import Block, ConvertOptions, Document
from caecilia_scribe.render import footnotes
from caecilia_scribe.render.tables import render_table

FOOTNOTES_HEADING = "## Catatan Kaki"
FIGURE_ALT = "Gambar"
FORMULA_MARK = "<!-- formula: raw -->"
MAX_HEADING_LEVEL = 6

# Line starts that would turn a paragraph line into another Markdown construct.
_HEADING_START = re.compile(r"^#{1,6}(?:\s|$)")
_SETEXT_OR_RULE = re.compile(r"^ {0,3}(?:=+|-+|(?:[-*_]\s*){3,})\s*$")
_ENUMERATED = re.compile(r"^\w{1,3}[.)]\s")


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _escape_line(line: str) -> str:
    if _HEADING_START.match(line) or line.startswith(">") or _SETEXT_OR_RULE.match(line):
        return "\\" + line.lstrip()
    return line


def render_paragraph(text: str) -> str:
    """A paragraph's Markdown: its lines, with structure-changing line starts escaped."""
    return "\n".join(_escape_line(line) for line in text.split("\n"))


def _list_item(block: Block, text: str) -> str:
    text = _one_line(text)
    if block.meta.get("enumerated") or _ENUMERATED.match(text):
        return text
    return f"- {text}"


def _code(block: Block) -> str:
    longest = max((len(run) for run in re.findall(r"`+", block.text)), default=0)
    fence = "`" * max(3, longest + 1)
    language = block.meta.get("code_language", "")
    return f"{fence}{language}\n{block.text}\n{fence}"


def _emphasis(text: str) -> str:
    text = _one_line(text).replace("*", "\\*")
    return f"*{text}*" if text else ""


def _quoted(value: str) -> str:
    # A JSON string is a valid YAML double-quoted scalar: quotes, backslashes and control
    # characters are escaped.
    return json.dumps(value, ensure_ascii=False)


def document_title(doc: Document) -> str:
    if doc.title:
        return doc.title
    return next((_one_line(b.text) for b in doc.blocks if b.type == "title"), "")


def front_matter(doc: Document, opts: ConvertOptions, version: str) -> str:
    generator = f"caecilia-scribe {version} (backend: {opts.backend})"
    return "\n".join(
        [
            "---",
            f"title: {_quoted(document_title(doc))}",
            f"source: {_quoted(doc.source_name)}",
            f"pages: {doc.page_count}",
            f"generator: {_quoted(generator)}",
            "---",
        ]
    )


@dataclass(frozen=True)
class Piece:
    """The Markdown of one block, in reading order.

    `blocks` lists the blocks whose text is in `markdown`: the block itself, then the captions
    linked to it (they are written right below it). `text` is the block's text after footnote
    linking; the chunker splits long paragraphs on it. A footnote piece holds its GFM
    definition (`[^1]: text`); `render_markdown()` moves those to the end of the document.
    """

    block: Block
    blocks: tuple[Block, ...]
    text: str
    markdown: str


def render_pieces(doc: Document) -> list[Piece]:
    """Render every block of the (postprocessed) IR on its own, in reading order."""
    ids = {b.id for b in doc.blocks if b.type != "caption"}
    captions: dict[str, list[Block]] = defaultdict(list)
    for block in doc.blocks:
        target = block.meta.get("caption_of")
        if block.type == "caption" and target in ids:
            captions[target].append(block)

    notes = {note.block_id: note for note in footnotes.collect(doc.blocks)}
    linked = footnotes.link(doc.blocks, list(notes.values()))
    figures_on_page: dict[int, int] = defaultdict(int)

    pieces: list[Piece] = []
    for block in doc.blocks:
        if block.type == "caption" and block.meta.get("caption_of") in ids:
            continue
        text = linked.get(block.id, block.text)
        if block.type == "footnote":
            note = notes[block.id]
            pieces.append(Piece(block, (block,), text, f"[^{note.label}]: {note.text}"))
            continue
        if block.type == "title":
            markdown = f"# {_one_line(text)}"
        elif block.type == "heading":
            level = min(max(block.level or 2, 1), MAX_HEADING_LEVEL)
            markdown = f"{'#' * level} {_one_line(text)}"
        elif block.type == "list_item":
            markdown = _list_item(block, text)
        elif block.type == "table":
            markdown = render_table(block.table) if block.table else ""
        elif block.type == "figure":
            figures_on_page[block.page] += 1
            markdown = f"![{FIGURE_ALT}](figure-{block.page}-{figures_on_page[block.page]})"
        elif block.type == "caption":
            markdown = _emphasis(text)
        elif block.type == "formula":
            markdown = f"{FORMULA_MARK}\n$$\n{text}\n$$"
        elif block.type == "code":
            markdown = _code(block)
        else:  # paragraph, and page furniture when headers_footers is disabled
            markdown = render_paragraph(text)
        attached = captions.get(block.id, [])
        markdown = join_parts([markdown, *(_emphasis(c.text) for c in attached)])
        pieces.append(Piece(block, (block, *attached), text, markdown))
    return pieces


def join_parts(parts: list[str]) -> str:
    """Join Markdown parts with one blank line, dropping empty parts."""
    return "\n\n".join(part for part in parts if part.strip())


def render_markdown(doc: Document, opts: ConvertOptions, *, version: str = __version__) -> str:
    """Render the (postprocessed) IR as Markdown."""
    pieces = render_pieces(doc)
    parts: list[str] = []
    if opts.front_matter:
        parts.append(front_matter(doc, opts, version))
    current_page: int | None = None
    for piece in pieces:
        if piece.block.type == "footnote":
            continue
        if opts.page_markers and piece.block.page != current_page:
            parts.append(f"<!-- page: {piece.block.page} -->")
            current_page = piece.block.page
        parts.append(piece.markdown)

    notes = [piece.markdown for piece in pieces if piece.block.type == "footnote"]
    if notes:
        parts.append(FOOTNOTES_HEADING)
        parts.extend(notes)

    body = join_parts(parts)
    return body.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n") + "\n"

# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""IR -> GitHub-flavoured Markdown (SPEC §7).

The renderer is pure: it reads the IR and returns text, never changing the document. Output
is deterministic: blocks are separated by exactly one blank line, lines end in "\\n", and the
text ends in exactly one newline.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict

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


def _paragraph(text: str) -> str:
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


def render_markdown(doc: Document, opts: ConvertOptions, *, version: str = __version__) -> str:
    """Render the (postprocessed) IR as Markdown."""
    ids = {b.id for b in doc.blocks if b.type != "caption"}
    captions: dict[str, list[Block]] = defaultdict(list)
    for block in doc.blocks:
        target = block.meta.get("caption_of")
        if block.type == "caption" and target in ids:
            captions[target].append(block)

    notes = footnotes.collect(doc.blocks)
    linked = footnotes.link(doc.blocks, notes)
    figures_on_page: dict[int, int] = defaultdict(int)

    parts: list[str] = []
    if opts.front_matter:
        parts.append(front_matter(doc, opts, version))
    current_page: int | None = None
    for block in doc.blocks:
        if block.type == "footnote" or (
            block.type == "caption" and block.meta.get("caption_of") in ids
        ):
            continue
        if opts.page_markers and block.page != current_page:
            parts.append(f"<!-- page: {block.page} -->")
            current_page = block.page
        text = linked.get(block.id, block.text)
        if block.type == "title":
            parts.append(f"# {_one_line(text)}")
        elif block.type == "heading":
            level = min(max(block.level or 2, 1), MAX_HEADING_LEVEL)
            parts.append(f"{'#' * level} {_one_line(text)}")
        elif block.type == "list_item":
            parts.append(_list_item(block, text))
        elif block.type == "table":
            parts.append(render_table(block.table) if block.table else "")
        elif block.type == "figure":
            figures_on_page[block.page] += 1
            parts.append(f"![{FIGURE_ALT}](figure-{block.page}-{figures_on_page[block.page]})")
        elif block.type == "caption":
            parts.append(_emphasis(text))
        elif block.type == "formula":
            parts.append(f"{FORMULA_MARK}\n$$\n{text}\n$$")
        elif block.type == "code":
            parts.append(_code(block))
        else:  # paragraph, and page furniture when headers_footers is disabled
            parts.append(_paragraph(text))
        parts.extend(_emphasis(c.text) for c in captions.get(block.id, []))

    if notes:
        parts.append(FOOTNOTES_HEADING)
        parts.extend(f"[^{note.label}]: {note.text}" for note in notes)

    body = "\n\n".join(part for part in parts if part.strip())
    return body.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n") + "\n"

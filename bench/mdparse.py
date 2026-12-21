# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Small, dependency-free Markdown reader for the benchmark metrics (SPEC §10.5, D-026).

The benchmark compares Markdown written by different systems: Scribe, Docling's own export,
AI chat assistants, and the Pandoc-flavoured ground truth. This module only needs to see
blocks, so it reads Markdown line by line instead of using a full parser:

- a YAML front matter block at the very top is split off (the ground truth carries one);
- ATX headings (``#`` to ``######``) become ``heading`` blocks with their level;
- consecutive lines starting with ``|`` become a ``table`` block when the second line is a
  ``|---|`` separator (as in GFM), and so do lines from a grid border such as ``+---+``.
  Pipe tables and Pandoc grid tables are both read into a full grid of cell texts, with a
  merged cell's text repeated in every position it covers (the same convention as Scribe's
  renderer);
- fenced code (```` ``` ```` or ``~~~``) becomes a ``code`` block;
- everything else, separated by blank lines, is a ``paragraph`` block.

``inline_plain`` strips inline Markdown (emphasis, links, images, footnote markers, HTML,
math delimiters) so that texts from different systems can be compared.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

import yaml

_FRONT_MATTER = re.compile(r"\A---[ \t]*\n(.*?\n)---[ \t]*(?:\n|\Z)", re.DOTALL)
_HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_TABLE_LINE = re.compile(r"^ {0,3}(?:\||\+[-=:+]+[ \t]*$)")
_COMMENT_ONLY = re.compile(r"^\s*<!--.*?-->\s*$")
_PIPE_SEPARATOR = re.compile(r"^\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?$")
_GRID_BORDER_CHARS = set("+-=|: ")

# Line prefixes that carry no text: list markers, block quotes, Pandoc table captions,
# footnote definitions.
_LINE_PREFIX = re.compile(r"^\s*(?:>\s*)*(?:[-*+]\s+|\d{1,3}[.)]\s+|:\s+|\[\^[^\]]+\]:\s*)?")

_INLINE_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"<!--.*?-->", re.DOTALL), " "),
    (re.compile(r"!\[([^\]]*)\]\([^)]*\)(?:\{[^}]*\})?"), r"\1"),
    (re.compile(r"\[\^[^\]]+\]"), ""),
    (re.compile(r"\[([^\]]+)\]\([^)]*\)"), r"\1"),
    (re.compile(r"<[^>\n]+>"), " "),
    (re.compile(r"(?<!\\)\*+"), ""),
    (re.compile(r"(?<![\w\\])_+|(?<!\\)_+(?!\w)"), ""),
    (re.compile(r"(?<!\\)~~"), ""),
    (re.compile(r"(?<!\\)`+"), ""),
    (re.compile(r"(?<!\\)\$+"), ""),
    (re.compile(r"\\([\\`*_{}\[\]()#+\-.!|$~<>])"), r"\1"),
)


@dataclass(frozen=True)
class Block:
    """One Markdown block: ``heading``, ``paragraph``, ``table`` or ``code``."""

    kind: str
    text: str
    level: int = 0
    rows: tuple[tuple[str, ...], ...] = field(default=())


def normalize(text: str) -> str:
    """NFC-normalize and collapse every run of whitespace into one space."""
    return " ".join(unicodedata.normalize("NFC", text).split())


def inline_plain(text: str) -> str:
    """Text without inline Markdown, normalized (see ``normalize``)."""
    for pattern, replacement in _INLINE_RULES:
        text = pattern.sub(replacement, text)
    return normalize(text)


def line_plain(line: str) -> str:
    """One source line as plain text: heading marks and line prefixes removed."""
    heading = _HEADING.match(line)
    if heading:
        return inline_plain(heading.group(2) or "")
    return inline_plain(_LINE_PREFIX.sub("", line, count=1))


def split_front_matter(markdown: str) -> tuple[dict[str, Any], str]:
    """Split a leading YAML front matter block from the body.

    Line endings are normalized to ``\\n`` and a byte order mark is dropped. A front matter
    that is not a YAML mapping is treated as part of the body.
    """
    text = markdown.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    match = _FRONT_MATTER.match(text)
    if not match:
        return {}, text
    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return {}, text
    if not isinstance(data, dict):
        return {}, text
    return data, text[match.end() :]


def parse_blocks(markdown: str) -> list[Block]:
    """The blocks of a Markdown document, in source order (front matter skipped)."""
    _, body = split_front_matter(markdown)
    blocks: list[Block] = []
    lines = body.split("\n")
    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            text = " ".join(line_plain(line) for line in paragraph)
            if normalize(text):
                blocks.append(Block("paragraph", normalize(text)))
            paragraph.clear()

    i = 0
    while i < len(lines):
        line = lines[i]
        fence = _FENCE.match(line)
        if fence:
            flush()
            marker = fence.group(1)
            content: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].lstrip().startswith(marker):
                content.append(lines[i])
                i += 1
            blocks.append(Block("code", normalize("\n".join(content))))
            i += 1
            continue
        heading = _HEADING.match(line)
        if heading:
            flush()
            blocks.append(
                Block("heading", inline_plain(heading.group(2) or ""), len(heading.group(1)))
            )
            i += 1
            continue
        if _starts_table(lines, i):
            flush()
            table_lines: list[str] = []
            while i < len(lines) and _TABLE_LINE.match(lines[i]):
                table_lines.append(lines[i].strip())
                i += 1
            rows = parse_table(table_lines)
            text = " ".join(cell for row in rows for cell in row if cell)
            blocks.append(Block("table", normalize(text), rows=rows))
            continue
        if not line.strip() or _COMMENT_ONLY.match(line):
            flush()
        else:
            paragraph.append(line)
        i += 1
    flush()
    return blocks


def _starts_table(lines: list[str], i: int) -> bool:
    """A grid border, or a pipe row directly followed by a ``|---|`` separator row (GFM).

    A lone line starting with ``|`` (such as ``|S| : jumlah kasus``) is ordinary text.
    """
    line = lines[i].strip()
    if not _TABLE_LINE.match(lines[i]):
        return False
    if line.startswith("+"):
        return True
    return i + 1 < len(lines) and bool(_PIPE_SEPARATOR.match(lines[i + 1].strip()))


def plain_text(markdown: str) -> str:
    """The whole document as one line of plain text (SPEC §10.5 ``text_sim`` input)."""
    return normalize(" ".join(block.text for block in parse_blocks(markdown)))


def parse_table(lines: list[str]) -> tuple[tuple[str, ...], ...]:
    """Cell texts of a pipe table or a Pandoc grid table (see the module docstring)."""
    if lines and lines[0].startswith("+"):
        return _parse_grid(lines)
    return _parse_pipe(lines)


def _parse_pipe(lines: list[str]) -> tuple[tuple[str, ...], ...]:
    rows: list[tuple[str, ...]] = []
    for line in lines:
        if _PIPE_SEPARATOR.match(line):
            continue
        body = line.strip()
        body = body[1:] if body.startswith("|") else body
        body = body[:-1] if body.endswith("|") and not body.endswith("\\|") else body
        rows.append(tuple(inline_plain(cell) for cell in re.split(r"(?<!\\)\|", body)))
    return tuple(rows)


def _is_grid_border(line: str) -> bool:
    return "+" in line and set(line) <= _GRID_BORDER_CHARS


def _parse_grid(lines: list[str]) -> tuple[tuple[str, ...], ...]:
    width = max(len(line) for line in lines)
    grid = [line.ljust(width) for line in lines]
    row_marks = [i for i, line in enumerate(grid) if _is_grid_border(line)]
    col_marks = sorted({j for i in row_marks for j, ch in enumerate(grid[i]) if ch == "+"})
    if len(row_marks) < 2 or len(col_marks) < 2:
        return ()
    n_rows, n_cols = len(row_marks) - 1, len(col_marks) - 1

    parent = list(range(n_rows * n_cols))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        parent[find(b)] = find(a)

    for r in range(n_rows):
        content = range(row_marks[r] + 1, row_marks[r + 1])
        for c in range(n_cols):
            if c + 1 < n_cols and all(grid[i][col_marks[c + 1]] != "|" for i in content):
                union(r * n_cols + c, r * n_cols + c + 1)
            if r + 1 < n_rows:
                border = grid[row_marks[r + 1]][col_marks[c] + 1 : col_marks[c + 1]]
                if "-" not in border and "=" not in border:
                    union(r * n_cols + c, (r + 1) * n_cols + c)

    boxes: dict[int, list[int]] = {}
    for r in range(n_rows):
        for c in range(n_cols):
            box = boxes.setdefault(find(r * n_cols + c), [r, c, r, c])
            box[2], box[3] = max(box[2], r), max(box[3], c)
    texts: dict[int, str] = {}
    for root, (r0, c0, r1, c1) in boxes.items():
        pieces = [
            grid[i][col_marks[c0] + 1 : col_marks[c1 + 1]]
            for i in range(row_marks[r0] + 1, row_marks[r1 + 1])
            if not _is_grid_border(grid[i][col_marks[c0] : col_marks[c1 + 1] + 1])
        ]
        texts[root] = inline_plain(" ".join(pieces))
    return tuple(tuple(texts[find(r * n_cols + c)] for c in range(n_cols)) for r in range(n_rows))

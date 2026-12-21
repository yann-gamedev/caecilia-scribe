# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Rule `paragraph_merge` (SPEC §6.4): rejoin paragraphs split by a column or page break.

Paragraph A absorbs the next paragraph B when all of these hold:

- A does not end with closing punctuation (`ends_closed`);
- B starts with a lowercase letter, or A ends with a hyphen;
- B is on another page or in another column than A, or A reaches the bottom of the text area;
- only page furniture or footnotes sit between them. Any other block (heading, table, figure,
  list item, caption, formula, code) stops the merge.

A merged block keeps A's id, `page` and bbox; `page_end` becomes B's last page when it differs
and `meta.merged_from` lists every original id in order. A hyphen at the end of A is resolved
with `hyphenation.join_across`, so reduplication like ``rumah-`` + ``rumah`` keeps its hyphen.
"""

from __future__ import annotations

from dataclasses import dataclass

from caecilia_scribe.models import BBox, Block, ConvertOptions, Document
from caecilia_scribe.postprocess._common import FURNITURE_TYPES, note
from caecilia_scribe.postprocess.hyphenation import join_across

RULE_ID = "paragraph_merge"

CLOSING_PUNCTUATION = ".!?:;"
CLOSING_WRAPPERS = "\"'”’»)]"
# A paragraph whose bottom edge is this close to the lowest body text counts as "at the bottom".
BOTTOM_TOLERANCE = 0.02
# Two boxes are in the same column when they share at least this much of the narrower width.
SAME_COLUMN_OVERLAP = 0.5

_TRANSPARENT_TYPES = FURNITURE_TYPES | {"footnote"}


def ends_closed(text: str) -> bool:
    """True when `text` ends a sentence: `. ! ? : ;`, optionally followed by quotes/brackets."""
    stripped = text.rstrip().rstrip(CLOSING_WRAPPERS).rstrip()
    return not stripped or stripped[-1] in CLOSING_PUNCTUATION


def _same_column(a: BBox, b: BBox) -> bool:
    overlap = min(a.x1, b.x1) - max(a.x0, b.x0)
    narrower = min(a.x1 - a.x0, b.x1 - b.x0)
    return narrower > 0 and overlap / narrower >= SAME_COLUMN_OVERLAP


@dataclass
class _Tail:
    """Where the most recently absorbed part of a paragraph sits."""

    page: int
    bbox: BBox | None


def _layout_allows(tail: _Tail, b: Block, text_bottom: float | None) -> bool:
    if b.page != tail.page:
        return True
    if tail.bbox is None:
        return False
    if b.bbox is not None and not _same_column(tail.bbox, b.bbox):
        return True
    return text_bottom is not None and tail.bbox.y1 >= text_bottom - BOTTOM_TOLERANCE


def _continues(a: Block, b: Block) -> bool:
    if ends_closed(a.text):
        return False
    first = b.text[:1]
    return a.text.rstrip().endswith("-") or (first.isalpha() and first.islower())


def _absorb(a: Block, b: Block) -> None:
    if a.text.rstrip().endswith("-"):
        a.text = join_across(a.text, b.text)
    else:
        a.text = f"{a.text.rstrip()} {b.text.lstrip()}"
    last_page = b.page_end or b.page
    if last_page != a.page:
        a.page_end = last_page
    merged = a.meta.get("merged_from", [a.id])
    a.meta["merged_from"] = [*merged, *b.meta.get("merged_from", [b.id])]
    for rule_id in b.meta.get("rules", []):
        note(a, rule_id)
    note(a, RULE_ID)


def apply(doc: Document, opts: ConvertOptions) -> Document:
    body_bottoms = [
        b.bbox.y1 for b in doc.blocks if b.bbox is not None and b.type not in _TRANSPARENT_TYPES
    ]
    text_bottom = max(body_bottoms, default=None)

    kept: list[Block] = []
    open_paragraph: Block | None = None
    tail: _Tail | None = None
    for block in doc.blocks:
        if block.type in _TRANSPARENT_TYPES:
            kept.append(block)
            continue
        if block.type != "paragraph":
            open_paragraph = tail = None
            kept.append(block)
            continue
        if (
            open_paragraph is not None
            and tail is not None
            and _continues(open_paragraph, block)
            and _layout_allows(tail, block, text_bottom)
        ):
            _absorb(open_paragraph, block)
            tail = _Tail(page=block.page_end or block.page, bbox=block.bbox)
            continue
        open_paragraph = block
        tail = _Tail(page=block.page_end or block.page, bbox=block.bbox)
        kept.append(block)
    doc.blocks = kept
    return doc

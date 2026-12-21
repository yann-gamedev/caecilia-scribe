# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Rule `float_order` (D-015): put tables and figures back where they sit on the page.

Docling places a table or figure that is narrower than the text column (a centred table) at
the end of its page's flow, after text that is printed below it (syn-001, syn-009). For each
`table` or `figure` F with a bbox, this rule looks at the blocks before F in reading order on
the same page. A block counts as "below F" when it is in the same column and starts at or under
F's bottom edge (or F's lowest caption). Columns are page halves, not text widths: a box is in
every half it reaches past the page middle (with a small gutter tolerance), and two boxes share
a column when they share a half. A short left-aligned line and a centred table therefore share
a column, while blocks in opposite columns of a two-column page do not. If there is such a
block, F moves, together with its linked captions, to just before the first of them.

Page furniture, footnotes and F's own captions are never used as anchors. The moved block
gets `meta.moved_before` (the anchor id) and `meta.rules`.
"""

from __future__ import annotations

from caecilia_scribe.models import BBox, Block, ConvertOptions, Document
from caecilia_scribe.postprocess._common import FURNITURE_TYPES, note

RULE_ID = "float_order"

FLOAT_TYPES = frozenset({"table", "figure"})
PAGE_MIDDLE = 0.5
GUTTER_TOLERANCE = 0.02
EDGE_TOLERANCE = 0.005
_ANCHOR_EXCLUDED = FURNITURE_TYPES | {"footnote"}


def _halves(box: BBox) -> set[str]:
    halves = set()
    if box.x0 < PAGE_MIDDLE - GUTTER_TOLERANCE:
        halves.add("left")
    if box.x1 > PAGE_MIDDLE + GUTTER_TOLERANCE:
        halves.add("right")
    return halves or {"left", "right"}  # a sliver on the middle line belongs to both


def _same_column(a: BBox, b: BBox) -> bool:
    return bool(_halves(a) & _halves(b))


def _anchor(blocks: list[Block], index: int, group: list[Block]) -> Block | None:
    float_block = blocks[index]
    assert float_block.bbox is not None
    bottom = max(b.bbox.y1 for b in group if b.bbox is not None)
    group_ids = {b.id for b in group}
    for candidate in blocks[:index]:
        if (
            candidate.id in group_ids
            or candidate.type in _ANCHOR_EXCLUDED
            or candidate.page != float_block.page
            or candidate.bbox is None
        ):
            continue
        if candidate.bbox.y0 >= bottom - EDGE_TOLERANCE and _same_column(
            candidate.bbox, float_block.bbox
        ):
            return candidate
    return None


def apply(doc: Document, opts: ConvertOptions) -> Document:
    blocks = list(doc.blocks)
    for float_block in [b for b in doc.blocks if b.type in FLOAT_TYPES and b.bbox is not None]:
        index = blocks.index(float_block)
        captions = [b for b in blocks if b.meta.get("caption_of") == float_block.id]
        group = sorted([float_block, *captions], key=blocks.index)
        anchor = _anchor(blocks, index, group)
        if anchor is None:
            continue
        rest = [b for b in blocks if b not in group]
        position = rest.index(anchor)
        blocks = rest[:position] + group + rest[position:]
        float_block.meta["moved_before"] = anchor.id
        note(float_block, RULE_ID)
    doc.blocks = blocks
    return doc

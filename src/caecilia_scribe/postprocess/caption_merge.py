# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Rule `caption_merge` (D-033): rejoin a caption whose second line was read as a heading.

Docling sometimes splits a two-line caption: the label (``Tabel 1.``) becomes a `caption` and
the description below it becomes a `heading` (real-002, page 5). That heading then breaks
the outline. Heading B is appended to caption A when:

- A's whole text is a caption label: ``Tabel``/``Table``/``Gambar``/``Figure``/``Fig.``/
  ``Grafik`` with an Arabic or Roman number, optionally ending in ``.`` or ``:``;
- B is the next block (page furniture is already gone) and on the same page;
- both have a bbox, B starts at most `MAX_GAP` below A's bottom edge, and the two overlap
  horizontally.

A keeps its id and type and gets the text ``"<A> <B>"``, the union of both bboxes and
`meta.merged_from`. B is removed.
"""

from __future__ import annotations

import re

from caecilia_scribe.models import BBox, Block, ConvertOptions, Document
from caecilia_scribe.postprocess._common import note

RULE_ID = "caption_merge"

MAX_GAP = 0.02
OVERLAP_TOLERANCE = 0.005

LABEL_RE = re.compile(
    r"(?:tabel|table|gambar|figure|fig\.|grafik)\s+(?:\d+(?:\.\d+)*|[ivxlc]+)[.:]?",
    re.IGNORECASE,
)


def is_bare_label(text: str) -> bool:
    """True when `text` is only a caption label such as ``Tabel 1.`` or ``Figure 3``."""
    return LABEL_RE.fullmatch(text.strip()) is not None


def _is_continuation(label: Block, nxt: Block) -> bool:
    a, b = label.bbox, nxt.bbox
    if a is None or b is None or nxt.page != label.page:
        return False
    gap = b.y0 - a.y1
    overlaps = b.x0 < a.x1 and a.x0 < b.x1
    return -OVERLAP_TOLERANCE <= gap <= MAX_GAP and overlaps


def _union(a: BBox, b: BBox) -> BBox:
    return BBox(x0=min(a.x0, b.x0), y0=min(a.y0, b.y0), x1=max(a.x1, b.x1), y1=max(a.y1, b.y1))


def apply(doc: Document, opts: ConvertOptions) -> Document:
    blocks: list[Block] = []
    i = 0
    while i < len(doc.blocks):
        block = doc.blocks[i]
        nxt = doc.blocks[i + 1] if i + 1 < len(doc.blocks) else None
        if (
            nxt is not None
            and block.type == "caption"
            and nxt.type == "heading"
            and is_bare_label(block.text)
            and _is_continuation(block, nxt)
        ):
            assert block.bbox is not None and nxt.bbox is not None
            block.text = f"{block.text.strip()} {nxt.text.strip()}"
            block.bbox = _union(block.bbox, nxt.bbox)
            block.meta["merged_from"] = [block.id, nxt.id]
            note(block, RULE_ID)
            blocks.append(block)
            i += 2
            continue
        blocks.append(block)
        i += 1
    doc.blocks = blocks
    return doc

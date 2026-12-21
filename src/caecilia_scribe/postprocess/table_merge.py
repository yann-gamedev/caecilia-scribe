# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Rule `table_merge` (D-013): rejoin a table that a page break split in two.

Docling returns a table that runs onto the next page as two `table` blocks, and may place the
second one after other blocks of that page (syn-005). Table B is appended to table A when:

- B is on the page right after A's last page and is the topmost body block there;
- A is the lowest body block on its last page (its own captions and footnotes aside);
- both have the same number of columns;
- B has no caption of its own.

A first row of B that repeats A's header row is dropped. B is removed from wherever it was,
A gets `page_end` and `meta.merged_from`. A table may continue over several pages.
"""

from __future__ import annotations

from caecilia_scribe.models import Block, ConvertOptions, Document, TableCell, TableData
from caecilia_scribe.postprocess._common import FURNITURE_TYPES, note

RULE_ID = "table_merge"

EDGE_TOLERANCE = 0.01
_IGNORED_TYPES = FURNITURE_TYPES | {"footnote"}


def _header_texts(table: TableData) -> list[str]:
    return [c.text for c in sorted(table.cells, key=lambda c: c.col) if c.row == 0 and c.is_header]


def _row_texts(table: TableData, row: int) -> list[str]:
    return [c.text for c in sorted(table.cells, key=lambda c: c.col) if c.row == row]


class _Layout:
    def __init__(self, doc: Document) -> None:
        self.captioned = {b.meta.get("caption_of") for b in doc.blocks if b.type == "caption"}
        self.by_page: dict[int, list[Block]] = {}
        for block in doc.blocks:
            if block.type not in _IGNORED_TYPES and block.bbox is not None:
                self.by_page.setdefault(block.page, []).append(block)

    def is_lowest(self, table: Block, tail: Block) -> bool:
        assert tail.bbox is not None
        bottom = tail.bbox.y1 + EDGE_TOLERANCE
        return not any(
            b.bbox is not None
            and b is not tail
            and b.meta.get("caption_of") != table.id
            and b.bbox.y1 > bottom
            for b in self.by_page.get(tail.page, [])
        )

    def is_topmost(self, block: Block) -> bool:
        assert block.bbox is not None
        top = block.bbox.y0 - EDGE_TOLERANCE
        return not any(
            b.bbox is not None and b is not block and b.bbox.y0 < top
            for b in self.by_page.get(block.page, [])
        )


def _append(a: Block, b: Block) -> None:
    assert a.table is not None and b.table is not None
    skip_first = _header_texts(a.table) != [] and _row_texts(b.table, 0) == _header_texts(a.table)
    offset = a.table.n_rows - (1 if skip_first else 0)
    for cell in sorted(b.table.cells, key=lambda c: (c.row, c.col)):
        if skip_first and cell.row == 0:
            continue
        a.table.cells.append(
            TableCell(
                row=cell.row + offset,
                col=cell.col,
                row_span=cell.row_span,
                col_span=cell.col_span,
                text=cell.text,
                is_header=False,
            )
        )
    a.table.n_rows = offset + b.table.n_rows
    a.page_end = b.page_end or b.page
    a.meta["merged_from"] = [*a.meta.get("merged_from", [a.id]), b.id]
    note(a, RULE_ID)


def apply(doc: Document, opts: ConvertOptions) -> Document:
    layout = _Layout(doc)
    removed: set[str] = set()
    for a in doc.blocks:
        if a.type != "table" or a.id in removed or a.table is None or a.bbox is None:
            continue
        tail = a
        while True:
            page = tail.page_end or tail.page
            candidate = next(
                (
                    b
                    for b in layout.by_page.get(page + 1, [])
                    if b.type == "table" and b.id not in removed and layout.is_topmost(b)
                ),
                None,
            )
            if (
                candidate is None
                or candidate.table is None
                or candidate.table.n_cols != a.table.n_cols
                or candidate.id in layout.captioned
                or not layout.is_lowest(a, tail)
            ):
                break
            _append(a, candidate)
            removed.add(candidate.id)
            tail = candidate
    doc.blocks = [b for b in doc.blocks if b.id not in removed]
    return doc

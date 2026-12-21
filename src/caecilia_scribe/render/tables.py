# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""IR tables -> GFM tables (SPEC §7, D-013).

- Merged cells: the text is repeated in every grid position the cell covers.
- Header: the leading rows that hold an `is_header` cell, or the first row when there is none.
  Several header rows are flattened into the single header row GFM allows: per column, the
  distinct stacked texts are joined with a space ("Tahun 2025 Negeri").
- Cell text: "|" is escaped as "\\|" and line breaks become spaces.
- A table with merged cells or a flattened header is "complex" (`meta.complex = true`).
"""

from __future__ import annotations

from caecilia_scribe.models import Document, TableData


def grid(table: TableData) -> list[list[str]]:
    """The table as `n_rows` x `n_cols` texts, with merged cells repeated and gaps empty."""
    rows = [["" for _ in range(table.n_cols)] for _ in range(table.n_rows)]
    for cell in sorted(table.cells, key=lambda c: (c.row, c.col)):
        for r in range(cell.row, min(cell.row + cell.row_span, table.n_rows)):
            for c in range(cell.col, min(cell.col + cell.col_span, table.n_cols)):
                rows[r][c] = cell.text
    return rows


def header_row_count(table: TableData) -> int:
    header_rows = {c.row for c in table.cells if c.is_header}
    count = 0
    while count in header_rows:
        count += 1
    return max(count, 1)


def is_complex(table: TableData) -> bool:
    spans = any(c.row_span > 1 or c.col_span > 1 for c in table.cells)
    return spans or header_row_count(table) > 1


def mark_complex_tables(doc: Document) -> None:
    """Set `meta.complex = True` on every table block whose GFM rendering is lossy."""
    for block in doc.blocks:
        if block.table is not None and is_complex(block.table):
            block.meta["complex"] = True


def _cell(text: str) -> str:
    return " ".join(text.replace("|", "\\|").split())


def _row(cells: list[str]) -> str:
    return "| " + " | ".join(_cell(c) for c in cells) + " |"


def render_table(table: TableData) -> str:
    if table.n_rows <= 0 or table.n_cols <= 0:
        return ""
    rows = grid(table)
    n_header = min(header_row_count(table), len(rows))
    header = []
    for col in range(table.n_cols):
        parts: list[str] = []
        for row in rows[:n_header]:
            text = row[col].strip()
            if text and text not in parts:
                parts.append(text)
        header.append(" ".join(parts))
    lines = [_row(header), "| " + " | ".join("---" for _ in header) + " |"]
    lines.extend(_row(row) for row in rows[n_header:])
    return "\n".join(lines)

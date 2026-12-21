# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

from caecilia_scribe.models import TableCell, TableData
from caecilia_scribe.render.tables import grid, is_complex, mark_complex_tables, render_table
from tests.irbuild import make_doc


def cell(row: int, col: int, text: str, **kw: object) -> TableCell:
    return TableCell(row=row, col=col, text=text, **kw)  # type: ignore[arg-type]


def test_simple_table_with_header() -> None:
    table = TableData(
        n_rows=2,
        n_cols=2,
        cells=[
            cell(0, 0, "A", is_header=True),
            cell(0, 1, "B", is_header=True),
            cell(1, 0, "1"),
            cell(1, 1, "2"),
        ],
    )
    assert render_table(table) == "| A | B |\n| --- | --- |\n| 1 | 2 |"
    assert not is_complex(table)


def test_first_row_is_header_when_none_is_marked() -> None:
    table = TableData(n_rows=2, n_cols=1, cells=[cell(0, 0, "x"), cell(1, 0, "y")])
    assert render_table(table) == "| x |\n| --- |\n| y |"


def test_pipes_and_newlines_in_cells() -> None:
    table = TableData(n_rows=1, n_cols=1, cells=[cell(0, 0, "a | b\nc  d", is_header=True)])
    assert render_table(table) == "| a \\| b c d |\n| --- |"


def test_missing_cells_become_empty() -> None:
    table = TableData(n_rows=2, n_cols=2, cells=[cell(0, 0, "A", is_header=True), cell(1, 1, "z")])
    assert render_table(table) == "| A |  |\n| --- | --- |\n|  | z |"


def test_merged_cells_are_repeated_and_complex() -> None:
    table = TableData(
        n_rows=3,
        n_cols=2,
        cells=[
            cell(0, 0, "K", is_header=True),
            cell(0, 1, "V", is_header=True),
            cell(1, 0, "Literasi", row_span=2),
            cell(1, 1, "78"),
            cell(2, 1, "71"),
        ],
    )
    assert grid(table) == [["K", "V"], ["Literasi", "78"], ["Literasi", "71"]]
    assert is_complex(table)


def test_multi_row_header_is_flattened() -> None:
    # syn-006 Table 1: "Tahun 2025" spans "Negeri"/"Swasta"; the corner cell is missing.
    table = TableData(
        n_rows=3,
        n_cols=3,
        cells=[
            cell(0, 0, "Jenjang", is_header=True),
            cell(0, 1, "Tahun 2025", col_span=2, is_header=True),
            cell(1, 1, "Negeri", is_header=True),
            cell(1, 2, "Swasta", is_header=True),
            cell(2, 0, "SD"),
            cell(2, 1, "120"),
            cell(2, 2, "45"),
        ],
    )
    assert render_table(table) == (
        "| Jenjang | Tahun 2025 Negeri | Tahun 2025 Swasta |\n"
        "| --- | --- | --- |\n"
        "| SD | 120 | 45 |"
    )
    assert is_complex(table)


def test_rowspan_header_is_not_repeated_in_flattened_header() -> None:
    table = TableData(
        n_rows=2,
        n_cols=2,
        cells=[
            cell(0, 0, "Nama", row_span=2, is_header=True),
            cell(0, 1, "Nilai", is_header=True),
            cell(1, 1, "Akhir", is_header=True),
        ],
    )
    assert render_table(table).split("\n")[0] == "| Nama | Nilai Akhir |"


def test_empty_table_renders_nothing() -> None:
    assert render_table(TableData(n_rows=0, n_cols=0, cells=[])) == ""


def test_mark_complex_tables() -> None:
    simple = TableData(n_rows=1, n_cols=1, cells=[cell(0, 0, "a")])
    merged = TableData(n_rows=1, n_cols=2, cells=[cell(0, 0, "a", col_span=2)])
    doc = make_doc({"type": "table", "table": simple}, {"type": "table", "table": merged})
    mark_complex_tables(doc)
    assert "complex" not in doc.blocks[0].meta
    assert doc.blocks[1].meta["complex"] is True

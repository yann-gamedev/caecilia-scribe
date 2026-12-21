# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

from typing import Any

from caecilia_scribe.models import ConvertOptions, TableCell, TableData
from caecilia_scribe.postprocess.table_merge import apply
from tests.irbuild import box, heading, make_doc, para

OPTS = ConvertOptions()
HEADER = ["No", "Kecamatan", "Siswa"]


def table(rows: list[list[str]], *, header: bool = True) -> TableData:
    cells = [
        TableCell(row=r, col=c, text=text, is_header=header and r == 0)
        for r, row in enumerate(rows)
        for c, text in enumerate(row)
    ]
    return TableData(n_rows=len(rows), n_cols=len(rows[0]), cells=cells)


def tbl(rows: list[list[str]], page: int, y0: float, y1: float, **kw: Any) -> dict[str, Any]:
    return {
        "type": "table",
        "table": table(rows, **kw),
        "page": page,
        "bbox": box(0.1, y0, 0.9, y1),
    }


FIRST = [HEADER, ["1", "Air Bening", "2.310"], ["2", "Batu Ampar", "1.475"]]
REST = [["3", "Cempaka", "990"], ["4", "Damar", "1.204"]]


def syn005_like(rest: list[list[str]] = REST, rest_header: bool = False) -> list[dict[str, Any]]:
    return [
        heading("1. Rekapitulasi", page=1, bbox=box(0.1, 0.2, 0.9, 0.22)),
        tbl(FIRST, 1, 0.25, 0.91),
        {"type": "caption", "text": "Tabel 1. Jumlah", "page": 1, "meta": {"caption_of": "b0002"}},
        {"type": "page_footer", "text": "1", "page": 1, "bbox": box(0.4, 0.95, 0.6, 0.97)},
        heading("2. Catatan", page=2, bbox=box(0.1, 0.42, 0.9, 0.44)),
        para("Jumlah guru mencakup guru tetap.", page=2, bbox=box(0.1, 0.45, 0.9, 0.48)),
        tbl(rest, 2, 0.09, 0.40, header=rest_header),
    ]


def test_continuation_is_merged_and_removed_from_its_position() -> None:
    out = apply(make_doc(*syn005_like()), OPTS)
    assert [b.id for b in out.blocks] == ["b0001", "b0002", "b0003", "b0004", "b0005", "b0006"]
    merged = out.blocks[1]
    assert merged.table is not None
    assert merged.table.n_rows == 5
    assert [c.text for c in merged.table.cells if c.row == 3] == ["3", "Cempaka", "990"]
    assert not any(c.is_header for c in merged.table.cells if c.row > 0)
    assert merged.page_end == 2
    assert merged.meta["merged_from"] == ["b0002", "b0007"]
    assert merged.meta["rules"] == ["table_merge"]


def test_repeated_header_row_is_dropped() -> None:
    out = apply(make_doc(*syn005_like([HEADER, *REST], rest_header=True)), OPTS)
    merged = out.blocks[1]
    assert merged.table is not None and merged.table.n_rows == 5
    assert [c.text for c in merged.table.cells if c.is_header] == HEADER


def test_spans_are_kept_with_row_offset() -> None:
    rest = table(REST, header=False)
    rest.cells[0].row_span = 2
    doc = make_doc(*syn005_like())
    doc.blocks[-1].table = rest
    merged = apply(doc, OPTS).blocks[1]
    assert merged.table is not None
    first = next(c for c in merged.table.cells if c.row == 3 and c.col == 0)
    assert first.row_span == 2


def test_different_column_count_is_not_merged() -> None:
    specs = syn005_like([["3", "Cempaka"], ["4", "Damar"]])
    assert len(apply(make_doc(*specs), OPTS).blocks) == 7


def test_table_not_at_top_of_next_page_is_not_merged() -> None:
    specs = syn005_like()
    specs[-1]["bbox"] = box(0.1, 0.60, 0.9, 0.80)  # below the paragraph
    assert len(apply(make_doc(*specs), OPTS).blocks) == 7


def test_first_table_not_at_bottom_is_not_merged() -> None:
    specs = syn005_like()
    specs.insert(2, para("Teks di bawah tabel.", page=1, bbox=box(0.1, 0.92, 0.9, 0.93)))
    assert len(apply(make_doc(*specs), OPTS).blocks) == 8


def test_table_with_own_caption_is_not_merged() -> None:
    specs = syn005_like()
    specs.append(
        {"type": "caption", "text": "Tabel 2.", "page": 2, "meta": {"caption_of": "b0007"}}
    )
    assert len(apply(make_doc(*specs), OPTS).blocks) == 8


def test_pages_must_be_consecutive() -> None:
    specs = syn005_like()
    for spec in specs[4:]:
        spec["page"] = 3
    assert len(apply(make_doc(*specs), OPTS).blocks) == 7


def test_footnotes_below_the_table_do_not_block() -> None:
    specs = syn005_like()
    specs.insert(
        2, {"type": "footnote", "text": "1 Catatan.", "page": 1, "bbox": box(0.1, 0.93, 0.9, 0.94)}
    )
    assert len(apply(make_doc(*specs), OPTS).blocks) == 7


def test_three_page_table_merges_twice() -> None:
    specs = [
        tbl(FIRST, 1, 0.1, 0.9),
        tbl(REST, 2, 0.1, 0.9, header=False),
        tbl([["5", "Enau", "800"]], 3, 0.1, 0.3, header=False),
    ]
    out = apply(make_doc(*specs), OPTS)
    assert len(out.blocks) == 1
    assert out.blocks[0].table is not None and out.blocks[0].table.n_rows == 6
    assert out.blocks[0].page_end == 3
    assert out.blocks[0].meta["merged_from"] == ["b0001", "b0002", "b0003"]

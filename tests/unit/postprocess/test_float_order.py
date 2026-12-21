# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

from caecilia_scribe.models import ConvertOptions
from caecilia_scribe.postprocess.float_order import apply
from tests.irbuild import box, heading, make_doc, para

OPTS = ConvertOptions()
FULL = (0.12, 0.88)


def at(y0: float, y1: float, x: tuple[float, float] = FULL):  # noqa: ANN201
    return box(x[0], y0, x[1], y1)


def syn001_like() -> list[dict]:
    # Docling order: "3. Ringkasan", "4. Latihan", list, then the centred table and caption.
    return [
        heading("3. Ringkasan", bbox=at(0.49, 0.50)),
        heading("4. Latihan", bbox=at(0.62, 0.63, (0.12, 0.25))),  # bbox only as wide as its text
        {"type": "list_item", "text": "1. Soal.", "bbox": at(0.64, 0.66)},
        {"type": "table", "bbox": at(0.52, 0.61, (0.35, 0.65))},
        {
            "type": "caption",
            "text": "Tabel 1.",
            "bbox": at(0.508, 0.518, (0.38, 0.62)),
            "meta": {"caption_of": "b0004"},
        },
    ]


def ids(doc) -> list[str]:  # noqa: ANN001
    return [b.id for b in doc.blocks]


def test_centred_table_is_moved_above_the_first_block_below_it() -> None:
    out = apply(make_doc(*syn001_like()), OPTS)
    assert ids(out) == ["b0001", "b0004", "b0005", "b0002", "b0003"]
    table = out.blocks[1]
    assert table.meta["moved_before"] == "b0002"
    assert table.meta["rules"] == ["float_order"]
    assert "rules" not in out.blocks[2].meta  # the caption only travels with its table


def test_table_already_in_place_is_not_moved() -> None:
    specs = syn001_like()
    specs[1]["bbox"] = at(0.45, 0.48)  # "4. Latihan" now sits above the table
    specs[2]["bbox"] = at(0.46, 0.47)
    out = apply(make_doc(*specs), OPTS)
    assert ids(out) == ["b0001", "b0002", "b0003", "b0004", "b0005"]
    assert "moved_before" not in out.blocks[3].meta


def test_other_column_is_ignored() -> None:
    doc = make_doc(
        para("Kolom kanan bawah.", bbox=at(0.6, 0.9, (0.52, 0.94))),
        {"type": "table", "bbox": at(0.1, 0.3, (0.06, 0.48))},
    )
    assert ids(apply(doc, OPTS)) == ["b0001", "b0002"]


def test_other_page_is_ignored() -> None:
    doc = make_doc(
        para("Halaman satu, bawah.", page=1, bbox=at(0.8, 0.9)),
        {"type": "figure", "page": 2, "bbox": at(0.1, 0.3)},
    )
    assert ids(apply(doc, OPTS)) == ["b0001", "b0002"]


def test_figures_are_moved_too_and_furniture_is_ignored() -> None:
    doc = make_doc(
        para("Di atas gambar.", bbox=at(0.1, 0.2)),
        {"type": "page_footer", "text": "1", "bbox": at(0.95, 0.97)},
        para("Di bawah gambar.", bbox=at(0.6, 0.7)),
        {"type": "figure", "bbox": at(0.3, 0.5, (0.3, 0.7))},
    )
    assert ids(apply(doc, OPTS)) == ["b0001", "b0002", "b0004", "b0003"]


def test_block_overlapping_vertically_does_not_count_as_below() -> None:
    doc = make_doc(
        para("Bersebelahan.", bbox=at(0.4, 0.55)),
        {"type": "table", "bbox": at(0.3, 0.5, (0.3, 0.7))},
    )
    assert ids(apply(doc, OPTS)) == ["b0001", "b0002"]


def test_floats_without_bbox_stay() -> None:
    doc = make_doc(para("Bawah.", bbox=at(0.8, 0.9)), {"type": "table"})
    assert ids(apply(doc, OPTS)) == ["b0001", "b0002"]


def test_column_check_uses_page_halves_not_text_width() -> None:
    # A short left-aligned line and a centred table do not overlap, yet share the column.
    doc = make_doc(
        para("Baris pendek.", bbox=at(0.6, 0.62, (0.12, 0.3))),
        {"type": "table", "bbox": at(0.3, 0.5, (0.35, 0.65))},
    )
    assert ids(apply(doc, OPTS)) == ["b0002", "b0001"]

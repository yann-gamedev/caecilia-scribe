# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.models import ConvertOptions
from caecilia_scribe.postprocess.paragraph_merge import apply, ends_closed
from tests.irbuild import box, heading, load_ir, make_doc, para, texts

OPTS = ConvertOptions()
LEFT_BOTTOM = box(0.06, 0.60, 0.48, 0.91)
RIGHT_TOP = box(0.52, 0.10, 0.94, 0.40)
LEFT_TOP = box(0.06, 0.10, 0.48, 0.40)
FULL_TOP = box(0.08, 0.10, 0.92, 0.40)
FULL_MID = box(0.08, 0.30, 0.92, 0.50)


def test_fixture_cross_page_merge_records_page_end_and_merged_from() -> None:
    out = apply(load_ir("paragraph_merge"), OPTS)
    merged = next(b for b in out.blocks if b.id == "b0002")
    assert merged.text.endswith("yang dihasilkan oleh anak-anak pada usia sekolah dasar.")
    assert merged.page == 1
    assert merged.page_end == 2
    assert merged.meta["merged_from"] == ["b0002", "b0005"]
    assert merged.meta["rules"] == ["paragraph_merge"]
    assert "b0005" not in {b.id for b in out.blocks}


def test_fixture_cross_column_hyphen_merge() -> None:
    out = apply(load_ir("paragraph_merge"), OPTS)
    merged = next(b for b in out.blocks if b.id == "b0014")
    assert merged.text == "Program dilaksanakan secara berkesinambungan di kedua sekolah."
    assert merged.page_end is None
    assert merged.meta["merged_from"] == ["b0014", "b0015"]


def test_fixture_negative_cases_are_untouched() -> None:
    out = apply(load_ir("paragraph_merge"), OPTS)
    remaining = texts(out)
    # A ends with a full stop
    assert "program tersebut dirancang bersama guru." in remaining
    # a heading sits between
    assert "observasi kelas selama delapan minggu." in remaining
    # a table sits between
    assert "skor rata-rata yang telah dibulatkan." in remaining
    # same column, next paragraph starts uppercase
    assert "Pengamat kemudian membandingkan catatan mereka." in remaining
    assert len(out.blocks) == 15  # 17 blocks, two merges


def test_fixture_hyphenated_splits_across_blocks() -> None:
    out = apply(load_ir("hyphenation"), OPTS)
    remaining = texts(out)
    assert "Data dianalisis secara berkesinambungan oleh tim peneliti." in remaining
    assert "Mereka mengunjungi rumah-rumah warga di desa." in remaining


def test_chained_merge_flattens_merged_from() -> None:
    doc = make_doc(
        para("Kalimat ini dimulai di halaman satu dan", page=1, bbox=LEFT_BOTTOM),
        para("berlanjut di halaman dua lalu", page=2, bbox=LEFT_BOTTOM),
        para("berakhir di halaman tiga.", page=3, bbox=LEFT_TOP),
    )
    out = apply(doc, OPTS)
    assert len(out.blocks) == 1
    block = out.blocks[0]
    assert block.text == (
        "Kalimat ini dimulai di halaman satu dan berlanjut di halaman dua lalu "
        "berakhir di halaman tiga."
    )
    assert (block.page, block.page_end) == (1, 3)
    assert block.meta["merged_from"] == ["b0001", "b0002", "b0003"]


def test_footnote_between_does_not_block() -> None:
    doc = make_doc(
        para("Paragraf ini berlanjut ke", page=1, bbox=LEFT_BOTTOM),
        {"type": "footnote", "text": "1 Catatan.", "page": 1},
        para("halaman berikutnya.", page=2, bbox=LEFT_TOP),
    )
    out = apply(doc, OPTS)
    assert texts(out) == ["Paragraf ini berlanjut ke halaman berikutnya.", "1 Catatan."]


@pytest.mark.parametrize(
    "between", [heading("2. METODE"), {"type": "figure"}, {"type": "list_item", "text": "- butir"}]
)
def test_structural_block_between_blocks_merge(between: dict) -> None:
    doc = make_doc(
        para("Paragraf ini berlanjut ke", page=1),
        {**between, "page": 2},
        para("halaman berikutnya.", page=2),
    )
    assert len(apply(doc, OPTS).blocks) == 3


def test_same_column_same_page_does_not_merge() -> None:
    doc = make_doc(
        para("Kalimat tanpa titik", bbox=FULL_TOP), para("lanjutan kecil.", bbox=FULL_MID)
    )
    assert len(apply(doc, OPTS).blocks) == 2


def test_bottom_of_text_area_merges_on_same_page() -> None:
    doc = make_doc(
        para("Teks di atas.", bbox=box(0.08, 0.05, 0.92, 0.20)),
        para("Paragraf terakhir di dasar halaman tanpa", bbox=box(0.08, 0.70, 0.92, 0.90)),
        para("lanjutan yang ditempatkan Docling sesudahnya.", bbox=box(0.08, 0.25, 0.92, 0.35)),
    )
    out = apply(doc, OPTS)
    assert len(out.blocks) == 2


def test_uppercase_continuation_needs_hyphen() -> None:
    doc = make_doc(
        para("Bagian ini membahas", page=1),
        para("Indonesia secara umum.", page=2),
        para("Nama kota Yogya-", page=2, bbox=LEFT_BOTTOM),
        para("Karta disebut.", page=2, bbox=RIGHT_TOP),
    )
    out = apply(doc, OPTS)
    assert texts(out) == [
        "Bagian ini membahas",
        "Indonesia secara umum.",
        "Nama kota YogyaKarta disebut.",
    ]


@pytest.mark.parametrize(
    ("text", "closed"),
    [
        ("Selesai.", True),
        ("Benarkah?", True),
        ("Sebagai berikut:", True),
        ("titik koma;", True),
        ('Ia berkata, "selesai."', True),
        ("Kutipan (selesai.)", True),
        ("Masih berlanjut", False),
        ("berkesi-", False),
        ("angka 3,", False),
    ],
)
def test_ends_closed(text: str, closed: bool) -> None:
    assert ends_closed(text) is closed

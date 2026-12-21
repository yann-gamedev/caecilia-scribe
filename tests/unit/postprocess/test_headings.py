# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.models import ConvertOptions, Document
from caecilia_scribe.postprocess.headings import apply, keyword_level, numbered_level
from tests.irbuild import heading, load_ir, make_doc, para

OPTS = ConvertOptions()


def levels(doc: Document) -> dict[str, int | None]:
    return {b.text: b.level for b in doc.blocks if b.type in ("title", "heading")}


@pytest.fixture(scope="module")
def fixture_out() -> Document:
    return apply(load_ir("headings"), OPTS)


def test_fixture_levels(fixture_out: Document) -> None:
    assert levels(fixture_out) == {
        "Analisis Wacana Berita Daring": 1,
        "ABSTRAK": 2,
        "ABSTRACT": 2,
        "1. PENDAHULUAN": 2,
        "2. TINJAUAN PUSTAKA": 2,
        "2.1 Kerangka Teori": 3,
        "2.1.1 Analisis Wacana Kritis": 4,
        "Subbagian Tanpa Nomor": 5,
        "Judul Kedua yang Salah Terdeteksi": 2,
        "3 METODE PENELITIAN": 2,
        "3.1. Data": 3,
        "II. LANDASAN ANALISIS": 2,
        "A. Sumber Data": 3,
        "B. Teknik Analisis": 3,
        "HASIL DAN PEMBAHASAN": 2,
        "Kesimpulan dan Saran": 2,
        "5. Referensi": 2,
    }


def test_fixture_only_one_title(fixture_out: Document) -> None:
    titles = [b for b in fixture_out.blocks if b.type == "title"]
    assert [t.id for t in titles] == ["b0001"]
    demoted = next(b for b in fixture_out.blocks if b.id == "b0015")
    assert demoted.type == "heading"
    assert "headings" in demoted.meta["rules"]


def test_fixture_text_is_never_changed() -> None:
    doc = load_ir("headings")
    out = apply(doc.model_copy(deep=True), OPTS)
    assert [b.text for b in out.blocks] == [b.text for b in doc.blocks]


def test_fixture_has_no_level_jumps(fixture_out: Document) -> None:
    last = 1
    for block in fixture_out.blocks:
        if block.type == "heading":
            assert block.level is not None and 2 <= block.level <= last + 1
            last = block.level


@pytest.mark.parametrize(
    ("text", "level"),
    [
        ("2. Metode", 2),
        ("2 Metode", 2),
        ("2.1 Data", 3),
        ("2.1. Data", 3),
        ("2.1.1 Uji", 4),
        ("Metode", None),
        ("2.1Data", None),
    ],
)
def test_numbered_level(text: str, level: int | None) -> None:
    assert numbered_level(text) == level


@pytest.mark.parametrize(
    "text",
    [
        "HASIL DAN PEMBAHASAN",
        "hasil dan pembahasan",
        "4. Kesimpulan",
        "V. DAFTAR PUSTAKA",
        "Metode Penelitian",
        "REFERENCES",
        "Abstrak:",
    ],
)
def test_section_keywords(text: str) -> None:
    assert keyword_level(text) == 2


def test_non_keyword() -> None:
    assert keyword_level("Hasil Wawancara Guru") is None


def test_jump_is_lowered() -> None:
    out = apply(make_doc(heading("1. PENDAHULUAN"), heading("1.1.1 Terlalu dalam")), OPTS)
    assert levels(out) == {"1. PENDAHULUAN": 2, "1.1.1 Terlalu dalam": 3}


def test_unnumbered_heading_follows_backend_level() -> None:
    doc = make_doc(
        {"type": "title", "text": "Judul"},
        heading("Pengantar", level=1),
        heading("Latar", level=2),
        heading("Fokus", level=None),
    )
    assert levels(apply(doc, OPTS)) == {"Judul": 1, "Pengantar": 2, "Latar": 3, "Fokus": 2}


def test_roman_numerals_and_letter_sequence() -> None:
    doc = make_doc(
        heading("I. PENDAHULUAN"),
        heading("A. Latar"),
        heading("B. Rumusan"),
        heading("C. Tujuan"),
        heading("D. Manfaat"),
        heading("II. KAJIAN"),
        heading("IV. Bukan Huruf"),
    )
    assert levels(apply(doc, OPTS)) == {
        "I. PENDAHULUAN": 2,
        "A. Latar": 3,
        "B. Rumusan": 3,
        "C. Tujuan": 3,
        "D. Manfaat": 3,
        "II. KAJIAN": 2,
        "IV. Bukan Huruf": 2,
    }


def test_letter_i_continues_a_letter_sequence() -> None:
    labels = "ABCDEFGHI"
    doc = make_doc(heading("1. METODE"), *[heading(f"{c}. Bagian {c}") for c in labels])
    out = levels(apply(doc, OPTS))
    assert out["I. Bagian I"] == 3


def test_title_on_page_one_wins() -> None:
    doc = make_doc(
        {"type": "title", "text": "Judul Sampul", "page": 2},
        {"type": "title", "text": "Judul Asli", "page": 1},
        para("Isi."),
    )
    out = apply(doc, OPTS)
    assert [(b.text, b.type, b.level) for b in out.blocks[:2]] == [
        ("Judul Sampul", "heading", 2),
        ("Judul Asli", "title", 1),
    ]


def test_title_elsewhere_when_page_one_has_none() -> None:
    doc = make_doc(para("Sampul", page=1), {"type": "title", "text": "Judul", "page": 2})
    out = apply(doc, OPTS)
    assert out.blocks[1].type == "title" and out.blocks[1].level == 1


def test_unchanged_heading_has_no_meta() -> None:
    out = apply(make_doc(heading("1. PENDAHULUAN", level=2)), OPTS)
    assert "rules" not in out.blocks[0].meta


# --- D-012: missing title, appendix subsections ---------------------------------------


def test_first_plain_heading_on_page_one_becomes_title_when_none_exists() -> None:
    doc = make_doc(
        heading("Modul 1: Pengantar Struktur Data"),
        para("Penulis"),
        heading("1. Tujuan"),
        heading("Catatan Tanpa Nomor"),
    )
    out = apply(doc, OPTS)
    assert [(b.type, b.level) for b in out.blocks if b.type != "paragraph"] == [
        ("title", 1),
        ("heading", 2),
        ("heading", 2),
    ]
    assert "headings" in out.blocks[0].meta["rules"]


@pytest.mark.parametrize(
    "first", ["ABSTRAK", "1. PENDAHULUAN", "I. PENDAHULUAN", "A. Latar", "Kesimpulan"]
)
def test_structural_first_heading_is_not_promoted(first: str) -> None:
    out = apply(make_doc(heading(first), heading("Bagian Lain")), OPTS)
    assert out.blocks[0].type == "heading"


def test_heading_after_first_section_heading_is_not_promoted() -> None:
    doc = make_doc(heading("ABSTRAK"), heading("Judul yang Terlambat"))
    assert [b.type for b in apply(doc, OPTS).blocks] == ["heading", "heading"]


def test_heading_not_on_page_one_is_not_promoted() -> None:
    doc = make_doc(para("Sampul", page=1), heading("Judul di Halaman Dua", page=2))
    assert apply(doc, OPTS).blocks[1].type == "heading"


def test_existing_title_prevents_promotion() -> None:
    doc = make_doc({"type": "title", "text": "Judul"}, heading("Subjudul Tanpa Nomor"))
    out = apply(doc, OPTS)
    assert [(b.type, b.level) for b in out.blocks] == [("title", 1), ("heading", 2)]


def test_appendix_subsections_sit_below_appendix_heading() -> None:
    doc = make_doc(
        heading("1. PENDAHULUAN"),
        heading("DAFTAR PUSTAKA"),
        heading("LAMPIRAN"),
        heading("Lampiran A. Contoh Halaman Judul"),
        heading("Lampiran B. Lembar Konsultasi"),
        heading("Appendix 2 Survey"),
    )
    assert levels(apply(doc, OPTS)) == {
        "1. PENDAHULUAN": 2,
        "DAFTAR PUSTAKA": 2,
        "LAMPIRAN": 2,
        "Lampiran A. Contoh Halaman Judul": 3,
        "Lampiran B. Lembar Konsultasi": 3,
        "Appendix 2 Survey": 3,
    }


def test_appendix_subsection_without_parent_keeps_normal_level() -> None:
    doc = make_doc(heading("1. PENDAHULUAN"), heading("Lampiran A. Kuesioner"))
    assert levels(apply(doc, OPTS))["Lampiran A. Kuesioner"] == 2


def test_document_title_follows_the_chosen_title() -> None:
    doc = make_doc(heading("Modul 1: Pengantar"), para("Isi."))
    assert apply(doc, OPTS).title == "Modul 1: Pengantar"
    assert apply(make_doc(heading("1. PENDAHULUAN")), OPTS).title is None

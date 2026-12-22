# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.models import ConvertOptions
from caecilia_scribe.postprocess.headers_footers import apply, is_page_number, normalize_key
from tests.irbuild import box, load_ir, make_doc, para, texts

OPTS = ConvertOptions()
TOP = box(0.1, 0.02, 0.9, 0.05)
BOTTOM = box(0.4, 0.95, 0.6, 0.97)
MIDDLE = box(0.1, 0.3, 0.9, 0.6)


def test_fixture_running_header_on_10_of_12_pages_is_removed() -> None:
    out = apply(load_ir("headers_footers"), OPTS)
    remaining = texts(out)
    assert not any(t.startswith("Jurnal Linguistik Terapan Indonesia") for t in remaining)
    assert not any(t.startswith("Halaman ") or t.startswith("- ") for t in remaining)
    assert {b.type for b in out.blocks} == {"paragraph"}


def test_fixture_body_text_in_top_zone_on_one_page_is_kept() -> None:
    out = apply(load_ir("headers_footers"), OPTS)
    remaining = texts(out)
    assert "Bagian ini melanjutkan pembahasan tentang variasi dialek." in remaining
    body = [t for t in remaining if t.startswith("Isi halaman")]
    assert len(body) == 24  # two body paragraphs on each of the 12 pages


def test_fixture_warns_when_more_than_30_percent_removed() -> None:
    # 23 of 48 blocks are furniture; 3 are labelled by the parser and do not count (D-012).
    out = apply(load_ir("headers_footers"), OPTS)
    assert len(out.warnings) == 1
    assert "headers_footers" in out.warnings[0]
    assert "20 dari 48" in out.warnings[0]


def test_no_warning_when_few_blocks_removed() -> None:
    doc = make_doc(
        {"type": "page_header", "text": "Jurnal", "bbox": TOP},
        *[para(f"Isi {i}.", bbox=MIDDLE) for i in range(5)],
    )
    out = apply(doc, OPTS)
    assert len(out.blocks) == 5
    assert out.warnings == []


def test_typed_furniture_is_always_removed() -> None:
    doc = make_doc(
        {"type": "page_header", "text": "Header", "bbox": MIDDLE},
        {"type": "page_number", "text": "7"},
        {"type": "page_footer", "text": "Footer"},
        para("Isi.", bbox=MIDDLE),
    )
    assert texts(apply(doc, OPTS)) == ["Isi."]


@pytest.mark.parametrize(
    "text",
    [
        "3",
        "Halaman 3",
        "halaman 3 dari 12",
        "Hal. 3",
        "hlm. 12",
        "Page 4",
        "- 3 -",
        "– 12 –",
        "3 | Jurnal Pendidikan Bahasa",
        "Jurnal Pendidikan Bahasa | 3",
        "3 / 12",
    ],
)
def test_page_number_patterns_in_zone_are_removed(text: str) -> None:
    assert is_page_number(text)
    doc = make_doc(para(text, bbox=BOTTOM), para("Isi.", bbox=MIDDLE))
    assert texts(apply(doc, OPTS)) == ["Isi."]


@pytest.mark.parametrize("text", ["Halaman muka", "2026 adalah tahun riset", "Tabel 3"])
def test_non_page_number_texts(text: str) -> None:
    assert not is_page_number(text)


def test_page_number_outside_zone_is_kept() -> None:
    doc = make_doc(para("3", bbox=MIDDLE))
    assert texts(apply(doc, OPTS)) == ["3"]


def test_repetition_needs_at_least_three_pages() -> None:
    doc = make_doc(
        para("Jurnal Kecil", page=1, bbox=TOP),
        para("Isi 1.", page=1, bbox=MIDDLE),
        para("Jurnal Kecil", page=2, bbox=TOP),
        para("Isi 2.", page=2, bbox=MIDDLE),
    )
    assert texts(apply(doc, OPTS)) == texts(doc)  # 2 of 2 pages, but fewer than 3


def test_repeated_text_outside_zones_is_kept() -> None:
    doc = make_doc(*[para("Catatan berulang", page=p, bbox=MIDDLE) for p in range(1, 5)])
    assert len(apply(doc, OPTS).blocks) == 4


def test_blocks_without_bbox_are_kept() -> None:
    doc = make_doc(*[para("Jurnal", page=p) for p in range(1, 5)])
    assert len(apply(doc, OPTS).blocks) == 4


def test_normalize_key() -> None:
    assert normalize_key("Jurnal  Linguistik | Vol. 4 | 12") == "jurnal linguistik | vol. # | #"


@pytest.mark.parametrize("text", ["·", "-", "—", "* * *"])
def test_punctuation_only_leftovers_in_zone_are_removed(text: str) -> None:
    doc = make_doc(para(text, bbox=BOTTOM), para("Isi.", bbox=MIDDLE), para(text, bbox=MIDDLE))
    assert texts(apply(doc, OPTS)) == ["Isi.", text]  # only the copy in the zone goes


def test_labelled_furniture_does_not_count_towards_the_warning() -> None:
    # syn-005 shape: a 2-page document where half the blocks are real headers/footers.
    doc = make_doc(
        *[
            spec
            for page in (1, 2)
            for spec in (
                {"type": "page_header", "text": "Laporan", "page": page, "bbox": TOP},
                para(f"Isi halaman {page}.", page=page, bbox=MIDDLE),
                {"type": "page_footer", "text": f"{page} -", "page": page, "bbox": BOTTOM},
            )
        ]
    )
    out = apply(doc, OPTS)
    assert texts(out) == ["Isi halaman 1.", "Isi halaman 2."]
    assert out.warnings == []


# --- Masthead on page 1 (D-035) ------------------------------------------------


def masthead_page(**title_kw: object) -> list[dict]:
    """Layout of real-002 page 1: journal name between two logos, article title below."""
    title = {
        "type": "heading",
        "text": "PENERAPAN DATA MINING",
        "level": 1,
        "bbox": box(0.076, 0.227, 0.923, 0.294),
        **title_kw,
    }
    return [
        {"type": "figure", "bbox": box(0.069, 0.081, 0.212, 0.183)},
        para("Jar's 1(2) (Juni 2023) 1-7 P-ISSN : 2985-3079", bbox=box(0.321, 0.069, 0.697, 0.081)),
        {
            "type": "heading",
            "text": "Jurnal Advance Research Informatika",
            "level": 1,
            "bbox": box(0.258, 0.12, 0.759, 0.137),
        },
        para("Informatika dan Sistem Informasi", bbox=box(0.335, 0.144, 0.682, 0.16)),
        para(
            "https://www.ejournalwiraraja.com/index.php/JARS", bbox=box(0.301, 0.187, 0.716, 0.199)
        ),
        title,
        para("IDDRUS, DEWI WULAN SARI", bbox=box(0.344, 0.311, 0.655, 0.326)),
        {"type": "figure", "bbox": box(0.818, 0.082, 0.91, 0.184)},
        para("Isi halaman dua.", page=2, bbox=MIDDLE),
    ]


def test_masthead_beside_logos_on_page_1_is_removed() -> None:
    out = apply(make_doc(*masthead_page()), OPTS)
    assert texts(out) == ["PENERAPAN DATA MINING", "IDDRUS, DEWI WULAN SARI", "Isi halaman dua."]
    assert "figure" not in {b.type for b in out.blocks}
    assert out.warnings == []


def test_masthead_is_kept_when_no_heading_lies_below_the_logos() -> None:
    doc = make_doc(*masthead_page(type="paragraph", level=None))
    assert len(apply(doc, OPTS).blocks) == len(doc.blocks)


def test_large_figure_at_top_is_not_a_logo() -> None:
    specs = masthead_page()
    specs[0] = {"type": "figure", "bbox": box(0.069, 0.081, 0.6, 0.183)}
    specs[7] = {"type": "figure", "bbox": box(0.1, 0.5, 0.4, 0.6)}
    assert len(apply(make_doc(*specs), OPTS).blocks) == len(specs)


def test_logo_band_is_only_checked_on_page_1() -> None:
    specs = [{**s, "page": 2} for s in masthead_page()[:-1]]
    specs.insert(0, para("Halaman satu.", page=1, bbox=MIDDLE))
    assert len(apply(make_doc(*specs), OPTS).blocks) == len(specs)

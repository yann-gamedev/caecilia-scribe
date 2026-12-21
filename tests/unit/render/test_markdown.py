# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.models import ConvertOptions, TableCell, TableData
from caecilia_scribe.render.markdown import render_markdown
from tests.irbuild import heading, make_doc, para

PLAIN = ConvertOptions(front_matter=False)


def md(*specs: dict, opts: ConvertOptions = PLAIN, **kw: object) -> str:
    return render_markdown(make_doc(*specs, **kw), opts, version="9.9.9")  # type: ignore[arg-type]


def test_title_heading_paragraph() -> None:
    out = md(
        {"type": "title", "text": "Judul"},
        heading("1. PENDAHULUAN", 2),
        heading("1.1 Data", 3),
        para("Isi."),
    )
    assert out == "# Judul\n\n## 1. PENDAHULUAN\n\n### 1.1 Data\n\nIsi.\n"


def test_heading_level_is_clamped() -> None:
    assert (
        md(heading("Dalam", 9), heading("Tanpa level", None)) == "###### Dalam\n\n## Tanpa level\n"
    )


def test_list_items_keep_enumeration() -> None:
    out = md(
        {"type": "list_item", "text": "1. Pertama", "meta": {"enumerated": True}},
        {"type": "list_item", "text": "a. Huruf"},
        {"type": "list_item", "text": "butir\nterpotong"},
    )
    assert out == "1. Pertama\n\na. Huruf\n\n- butir terpotong\n"


def test_paragraph_lines_that_look_like_markup_are_escaped() -> None:
    out = md(
        para("# bukan heading"), para("> bukan kutipan"), para("baris\n---"), para("teks\n===")
    )
    assert out == "\\# bukan heading\n\n\\> bukan kutipan\n\nbaris\n\\---\n\nteks\n\\===\n"


def test_code_block_uses_a_long_enough_fence() -> None:
    out = md(
        {"type": "code", "text": "print(1)", "meta": {"code_language": "python"}},
        {"type": "code", "text": "a ``` b"},
    )
    assert out == "```python\nprint(1)\n```\n\n````\na ``` b\n````\n"


def test_formula_is_raw_and_marked() -> None:
    assert (
        md({"type": "formula", "text": "Q = β0 + ε"})
        == "<!-- formula: raw -->\n$$\nQ = β0 + ε\n$$\n"
    )


def test_figures_are_numbered_per_page_with_captions_below() -> None:
    out = md(
        {"type": "caption", "text": "Gambar 1. Rata-rata*", "meta": {"caption_of": "b0002"}},
        {"type": "figure", "page": 1},
        {"type": "figure", "page": 1},
        {"type": "figure", "page": 2},
    )
    assert out == (
        "![Gambar](figure-1-1)\n\n*Gambar 1. Rata-rata\\**\n\n"
        "![Gambar](figure-1-2)\n\n![Gambar](figure-2-1)\n"
    )


def test_table_with_caption_and_orphan_caption() -> None:
    table = TableData(n_rows=1, n_cols=1, cells=[TableCell(row=0, col=0, text="A", is_header=True)])
    out = md(
        {"type": "table", "table": table},
        {"type": "caption", "text": "Tabel 1. Data", "meta": {"caption_of": "b0001"}},
        {"type": "caption", "text": "Caption yatim", "meta": {"caption_of": "b9999"}},
    )
    assert out == "| A |\n| --- |\n\n*Tabel 1. Data*\n\n*Caption yatim*\n"


def test_footnotes_are_collected_at_the_end() -> None:
    out = md(
        para("Pengelola daerah1."),
        {"type": "footnote", "text": "1Balai wilayah sungai."},
        para("Paragraf berikutnya."),
    )
    assert out == (
        "Pengelola daerah[^1].\n\nParagraf berikutnya.\n\n"
        "## Catatan Kaki\n\n[^1]: Balai wilayah sungai.\n"
    )


def test_page_markers() -> None:
    out = md(
        para("Satu.", page=1),
        {"type": "footnote", "text": "1Catatan.", "page": 1},
        para("Dua.", page=2),
        para("Tiga.", page=2),
        opts=ConvertOptions(front_matter=False, page_markers=True),
    )
    assert out == (
        "<!-- page: 1 -->\n\nSatu.\n\n<!-- page: 2 -->\n\nDua.\n\nTiga.\n\n"
        "## Catatan Kaki\n\n[^1]: Catatan.\n"
    )


def test_front_matter_escapes_quotes() -> None:
    doc = make_doc({"type": "title", "text": 'Analisis "Wacana" \\ Daring'}, page_count=3)
    out = render_markdown(doc, ConvertOptions(), version="1.2.3")
    assert out == (
        "---\n"
        'title: "Analisis \\"Wacana\\" \\\\ Daring"\n'
        'source: "t.pdf"\n'
        "pages: 3\n"
        'generator: "caecilia-scribe 1.2.3 (backend: docling)"\n'
        "---\n\n"
        '# Analisis "Wacana" \\ Daring\n'
    )


def test_front_matter_prefers_document_title_and_allows_none() -> None:
    doc = make_doc(para("Isi."))
    assert 'title: ""' in render_markdown(doc, ConvertOptions(), version="1")
    doc.title = "Dari parser"
    assert 'title: "Dari parser"' in render_markdown(doc, ConvertOptions(), version="1")


@pytest.mark.parametrize("specs", [(), (para("  "),)])
def test_empty_output_still_ends_in_one_newline(specs: tuple) -> None:
    assert md(*specs) == "\n"


def test_furniture_is_rendered_as_text_when_kept() -> None:
    assert md({"type": "page_header", "text": "Jurnal"}) == "Jurnal\n"


def test_crlf_never_reaches_the_output() -> None:
    assert md(para("a\r\nb")) == "a\nb\n"


def test_render_does_not_mutate_the_document() -> None:
    doc = make_doc(para("daerah1."), {"type": "footnote", "text": "1Catatan."})
    before = doc.model_dump_json()
    render_markdown(doc, ConvertOptions(), version="1")
    assert doc.model_dump_json() == before

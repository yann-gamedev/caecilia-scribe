# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

from caecilia_scribe.models import ConvertOptions, TableCell, TableData
from caecilia_scribe.postprocess.unicode_norm import apply, normalize_text
from tests.irbuild import make_doc, para, texts

OPTS = ConvertOptions()


def test_ligatures_are_expanded() -> None:
    assert normalize_text("\ufb01lsafat dan re\ufb02eksi") == "filsafat dan refleksi"


def test_odd_spaces_become_plain_spaces() -> None:
    assert (
        normalize_text("satu\u00a0dua\u2009tiga\u3000empat\u202flima") == "satu dua tiga empat lima"
    )


def test_soft_hyphen_and_control_characters_are_removed() -> None:
    assert normalize_text("pengem\u00adbangan") == "pengembangan"
    assert normalize_text("a\x00b\x07c\u200bd\ufeffe") == "abcde"


def test_tabs_and_carriage_returns() -> None:
    assert normalize_text("kolom\tdua") == "kolom dua"
    assert normalize_text("buku-\r\nbuku") == "buku-\nbuku"


def test_newline_is_kept_but_spaces_around_it_are_trimmed() -> None:
    assert normalize_text("buku- \n  buku") == "buku-\nbuku"


def test_double_spaces_collapse_and_text_is_trimmed() -> None:
    assert normalize_text("  Data   dikumpulkan  melalui tes.  ") == "Data dikumpulkan melalui tes."


def test_empty_text_blocks_are_removed_but_tables_and_figures_stay() -> None:
    table = TableData(n_rows=1, n_cols=1, cells=[TableCell(row=0, col=0, text=" A\u00a0 B ")])
    doc = make_doc(
        para("Isi pertama."),
        para(" \u00a0\u00ad "),
        {"type": "formula", "text": ""},
        {"type": "figure", "text": ""},
        {"type": "table", "text": "", "table": table},
        para("Isi kedua."),
    )
    out = apply(doc, OPTS)
    assert [b.type for b in out.blocks] == ["paragraph", "figure", "table", "paragraph"]
    assert [b.id for b in out.blocks] == ["b0001", "b0004", "b0005", "b0006"]
    assert out.blocks[2].table is not None
    assert out.blocks[2].table.cells[0].text == "A B"


def test_changes_are_recorded_in_meta() -> None:
    out = apply(make_doc(para("re\ufb02eksi"), para("Sudah bersih.")), OPTS)
    assert out.blocks[0].meta["rules"] == ["unicode_norm"]
    assert "rules" not in out.blocks[1].meta
    assert texts(out) == ["refleksi", "Sudah bersih."]


def test_nfkc_folds_math_alphanumerics_in_formulas() -> None:
    out = apply(
        make_doc({"type": "formula", "text": "\U0001d444 = \U0001d6fd0 + \U0001d6fd1\U0001d443"}),
        OPTS,
    )
    assert out.blocks[0].text == "Q = β0 + β1P"


def test_code_keeps_inner_spacing() -> None:
    out = apply(make_doc({"type": "code", "text": "x  =  1\u00a0 "}), OPTS)
    assert out.blocks[0].text == "x  =  1"

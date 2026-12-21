# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.models import ConvertOptions, TableCell, TableData
from caecilia_scribe.postprocess.hyphenation import apply, join_across, join_pair
from tests.irbuild import load_ir, make_doc, para, texts

OPTS = ConvertOptions()


@pytest.mark.parametrize(
    ("left", "right", "expected"),
    [
        # SPEC §11 required cases
        ("buku", "buku", "buku-buku"),
        ("buku", "bukunya", "buku-bukunya"),
        ("pengem", "bangan", "pengembangan"),
        ("non", "formal", "non-formal"),
        # configured prefixes
        ("pra", "sejarah", "pra-sejarah"),
        # reduplication, case-insensitive
        ("Anak", "anak", "Anak-anak"),
        # D-009: shared base of >= 3 letters (affixed reduplication)
        ("kemerah", "merahan", "kemerah-merahan"),
        ("bermain", "main", "bermain-main"),
        ("berlari", "lari", "berlari-lari"),
        # D-009: a 2-letter "base" is ordinary hyphenation
        ("me", "mengaruhi", "memengaruhi"),
        ("se", "sekali", "sesekali"),
        # sound-changing reduplication exceptions
        ("sayur", "mayur", "sayur-mayur"),
        ("bolak", "balik", "bolak-balik"),
        ("lauk", "pauk", "lauk-pauk"),
        ("tolong", "menolong", "tolong-menolong"),
        ("sayur", "mayurnya", "sayur-mayurnya"),
        # D-009: digits and single characters keep the hyphen
        ("45", "58", "45-58"),
        ("uji", "t", "uji-t"),
        ("e", "mail", "e-mail"),
        ("sinar", "X", "sinar-X"),
        # abbreviations keep the hyphen
        ("DNA", "binding", "DNA-binding"),
        ("PT", "nya", "PT-nya"),
        # case is preserved when joining
        ("Pengem", "bangan", "Pengembangan"),
    ],
)
def test_join_pair(left: str, right: str, expected: str) -> None:
    assert join_pair(left, right) == expected


def test_in_block_breaks() -> None:
    doc = make_doc(
        para("Penelitian ini membahas buku-\nbuku pelajaran dan pengem-\nbangan kurikulum.")
    )
    out = apply(doc, OPTS)
    assert (
        out.blocks[0].text
        == "Penelitian ini membahas buku-buku pelajaran dan pengembangan kurikulum."
    )
    assert out.blocks[0].meta["rules"] == ["hyphenation"]
    assert out.blocks[0].meta["hyphen_joins"] == ["buku-buku", "pengembangan"]


def test_fixture_in_block_cases() -> None:
    out = apply(load_ir("hyphenation"), OPTS)
    got = texts(out)
    assert got[0] == "Penelitian ini membahas buku-buku pelajaran dan pengembangan kurikulum."
    assert got[1] == "Pendidikan non-formal dan masa pra-sejarah tetap memakai tanda hubung."
    assert (
        got[2] == "Siswa membaca buku-bukunya setiap hari, sementara sayur-mayur dijual di pasar."
    )
    assert got[3] == "Anak-anak bermain di halaman sekolah."
    assert got[4] == "Layanan e-mail dan uji-t digunakan dalam penelitian."
    assert got[5] == "Faktor lingkungan ikut memengaruhi hasil belajar siswa."
    # Cross-block splits are left for paragraph_merge.
    assert got[6:] == [
        "Data dianalisis secara berkesi-",
        "nambungan oleh tim peneliti.",
        "Mereka mengunjungi rumah-",
        "rumah warga di desa.",
    ]


def test_hyphen_with_spaces_around_newline() -> None:
    out = apply(make_doc(para("buku- \n  buku")), OPTS)
    assert out.blocks[0].text == "buku-buku"


def test_untouched_blocks_have_no_meta() -> None:
    out = apply(make_doc(para("Tanpa pemenggalan, tetapi ada kata-kata.")), OPTS)
    assert "rules" not in out.blocks[0].meta


def test_code_and_formula_are_not_touched() -> None:
    doc = make_doc({"type": "code", "text": "x = a-\nb"}, {"type": "formula", "text": "a-\nb"})
    assert texts(apply(doc, OPTS)) == ["x = a-\nb", "a-\nb"]


def test_table_cells_are_joined() -> None:
    table = TableData(n_rows=1, n_cols=1, cells=[TableCell(row=0, col=0, text="pengem-\nbangan")])
    out = apply(make_doc({"type": "table", "table": table}), OPTS)
    assert out.blocks[0].table is not None
    assert out.blocks[0].table.cells[0].text == "pengembangan"


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (
            "Data dianalisis secara berkesi-",
            "nambungan oleh tim.",
            "Data dianalisis secara berkesinambungan oleh tim.",
        ),
        ("Mereka mengunjungi rumah-", "rumah warga.", "Mereka mengunjungi rumah-rumah warga."),
        ("Rentang halaman 45-", "58 dibahas.", "Rentang halaman 45-58 dibahas."),
        ("Garis -", "pemisah", "Garis - pemisah"),
    ],
)
def test_join_across(a: str, b: str, expected: str) -> None:
    assert join_across(a, b) == expected

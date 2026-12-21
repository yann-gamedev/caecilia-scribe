# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.chunking.roles import ROLE_KEYWORDS, detect_role


@pytest.mark.parametrize(
    ("heading", "role"),
    [
        ("ABSTRAK", "abstract"),
        ("Abstract", "abstract"),
        ("Intisari", "abstract"),
        ("UCAPAN TERIMA KASIH", "acknowledgment"),
        ("Acknowledgment", "acknowledgment"),
        ("Acknowledgements", "acknowledgment"),
        ("DAFTAR PUSTAKA", "references"),
        ("5. Referensi", "references"),
        ("References", "references"),
        ("BIBLIOGRAPHY", "references"),
        ("LAMPIRAN", "appendix"),
        ("Appendix", "appendix"),
        ("Lampiran A. Contoh Halaman Judul", "appendix"),
        ("Appendix 2: Questionnaire", "appendix"),
    ],
)
def test_keywords_map_to_roles(heading: str, role: str) -> None:
    assert detect_role(heading) == role


@pytest.mark.parametrize(
    "heading",
    [
        "5. DAFTAR PUSTAKA",
        "5 DAFTAR PUSTAKA",
        "V. DAFTAR PUSTAKA",
        "E. Daftar Pustaka",
        "6.1 Daftar Pustaka",
        "daftar   pustaka:",
        "Daftar Pustaka.",
    ],
)
def test_numbering_case_spacing_and_trailing_punctuation_are_ignored(heading: str) -> None:
    assert detect_role(heading) == "references"


@pytest.mark.parametrize(
    "heading",
    [
        "1. Pendahuluan",
        "Tinjauan Pustaka",  # contains "pustaka" but is body text
        "Referensi Silang Antarbab",  # starts with a keyword but is not that section
        "Lampiran yang Perlu Disiapkan",  # "Lampiran" + a word, not an appendix label
        "",
    ],
)
def test_other_headings_are_body(heading: str) -> None:
    assert detect_role(heading) == "body"


def test_keyword_table_covers_every_keyword_role() -> None:
    assert set(ROLE_KEYWORDS) == {"abstract", "acknowledgment", "references", "appendix"}
    for keywords in ROLE_KEYWORDS.values():
        assert all(k == k.casefold() for k in keywords)

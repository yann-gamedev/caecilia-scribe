# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.render.footnotes import collect, link
from tests.irbuild import make_doc, para


def note(text: str, page: int = 1) -> dict:
    return {"type": "footnote", "text": text, "page": page}


def test_number_is_taken_from_the_text() -> None:
    notes = collect(
        make_doc(note("1Pengelola sumber daya air."), note("2 Data tahun 2023.")).blocks
    )
    assert [(n.label, n.text) for n in notes] == [
        ("1", "Pengelola sumber daya air."),
        ("2", "Data tahun 2023."),
    ]


def test_unnumbered_footnotes_get_sequential_labels() -> None:
    notes = collect(make_doc(note("Catatan tanpa nomor."), note("Lagi.")).blocks)
    assert [n.label for n in notes] == ["1", "2"]
    assert all(n.number is None for n in notes)


def test_repeated_numbers_get_unique_labels() -> None:
    notes = collect(
        make_doc(
            note("1Pertama.", page=1), note("1Kedua.", page=3), note("1Ketiga.", page=3)
        ).blocks
    )
    assert [n.label for n in notes] == ["1", "1-p3", "1-p3-2"]


def test_reference_glued_to_a_word_is_linked_once() -> None:
    doc = make_doc(
        para("Pengelola daerah1. Lalu daerah1 lagi."),
        note("1Penjelasan."),
    )
    texts = link(doc.blocks, collect(doc.blocks))
    assert texts == {"b0001": "Pengelola daerah[^1]. Lalu daerah1 lagi."}


@pytest.mark.parametrize(
    "text", ["Tahun 2021 dan 1 orang.", "Rumus H2O.", "Kode abc12.", "COVID-1."]
)
def test_numbers_that_are_not_references_stay(text: str) -> None:
    doc = make_doc(para(text), note("1Penjelasan."), note("2Lagi."))
    assert link(doc.blocks, collect(doc.blocks)) == {}


def test_only_blocks_on_the_footnote_page_are_searched() -> None:
    doc = make_doc(
        para("Lihat bagian1.", page=1), para("Data akhir2.", page=2), note("2Catatan.", page=2)
    )
    assert link(doc.blocks, collect(doc.blocks)) == {"b0002": "Data akhir[^2]."}

# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

from caecilia_scribe.chunking.roles import assign_roles
from caecilia_scribe.models import Document
from tests.irbuild import heading, make_doc, para


def roles(doc: Document) -> list[str]:
    return [b.meta["role"] for b in doc.blocks]


def test_blocks_before_the_first_heading_are_front_matter() -> None:
    doc = make_doc(
        {"type": "title", "text": "Judul Artikel", "level": 1},
        para("Penulis, Universitas"),
        heading("ABSTRAK", 2),
        para("Ringkasan."),
    )
    assign_roles(doc)
    assert roles(doc) == ["front_matter", "front_matter", "abstract", "abstract"]


def test_document_without_headings_is_all_front_matter() -> None:
    doc = make_doc(para("Satu."), para("Dua."))
    assign_roles(doc)
    assert roles(doc) == ["front_matter", "front_matter"]


def test_subsections_inherit_the_top_level_role() -> None:
    doc = make_doc(
        heading("1. Pendahuluan", 2),
        para("Isi."),
        heading("LAMPIRAN", 2),
        heading("Lampiran A. Kuesioner", 3),
        para("Pertanyaan."),
        heading("4.1 Tabel Data", 4),
        {"type": "table"},
        heading("5. DAFTAR PUSTAKA", 2),
        para("Budi. 2020."),
    )
    assign_roles(doc)
    assert roles(doc) == [
        "body",
        "body",
        "appendix",
        "appendix",
        "appendix",
        "appendix",
        "appendix",
        "references",
        "references",
    ]


def test_role_comes_from_the_top_level_heading_only() -> None:
    # SPEC §8.2a: a keyword nested under a body section does not change the role.
    doc = make_doc(heading("BAB V PENUTUP", 2), heading("Daftar Pustaka", 3), para("Budi."))
    assign_roles(doc)
    assert roles(doc) == ["body", "body", "body"]


def test_a_new_top_level_heading_resets_the_role() -> None:
    doc = make_doc(
        heading("DAFTAR PUSTAKA", 2),
        heading("Buku", 3),
        heading("Lampiran", 2),
        heading("Kesimpulan", 2),
    )
    assign_roles(doc)
    assert roles(doc) == ["references", "references", "appendix", "body"]


def test_heading_without_level_counts_as_level_two() -> None:
    doc = make_doc(
        heading("DAFTAR PUSTAKA", None),
        heading("Buku", 3),
        heading("Kesimpulan", None),
    )
    assign_roles(doc)
    assert roles(doc) == ["references", "references", "body"]


def test_footnotes_and_captions_take_the_role_of_their_section() -> None:
    doc = make_doc(
        heading("Ucapan Terima Kasih", 2),
        {"type": "footnote", "text": "1 Hibah."},
        {"type": "caption", "text": "Tabel 1."},
    )
    assign_roles(doc)
    assert roles(doc) == ["acknowledgment"] * 3


def test_existing_meta_is_kept() -> None:
    doc = make_doc(heading("Abstract", 2, meta={"rules": ["headings"]}))
    assign_roles(doc)
    assert doc.blocks[0].meta == {"rules": ["headings"], "role": "abstract"}

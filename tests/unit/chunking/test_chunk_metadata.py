# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Task 6.9: chunk metadata (SPEC §8.3)."""

from typing import Any

from caecilia_scribe.chunking.chunker import chunk_document
from caecilia_scribe.models import Chunk, ConvertOptions, Document, TableCell, TableData
from tests.irbuild import heading, make_doc, para

SMALL = ConvertOptions(max_tokens=60, min_tokens=5)


def sentence(i: int) -> str:
    return f"Kalimat nomor {i} menjelaskan struktur data linear secara ringkas."


def table(rows: int, **kw: Any) -> dict[str, Any]:
    cells = [TableCell(row=r, col=c, text=f"sel {r} {c}") for r in range(rows) for c in range(2)]
    return {"type": "table", "table": TableData(n_rows=rows, n_cols=2, cells=cells), **kw}


def sample() -> Document:
    return make_doc(
        {"type": "title", "text": "Judul", "level": 1, "page": 1},
        para("Penulis.", page=1),
        heading("1. Pendahuluan", 2, page=1),
        para(" ".join(sentence(i) for i in range(6)), page=1, page_end=2),
        table(3, page=2),
        {"type": "caption", "text": "Tabel 1.", "page": 2, "meta": {"caption_of": "b0005"}},
        {"type": "footnote", "text": "1 Catatan.", "page": 2},
        heading("2. Metode", 2, page=3),
        heading("2.1 Data", 3, page=3),
        {"type": "list_item", "text": "- butir", "page": 3},
        {"type": "formula", "text": "E = mc^2", "page": 4},
        heading("DAFTAR PUSTAKA", 2, page=5),
        para("Budi. 2020. Buku.", page=5),
    )


def test_chunk_ids_start_at_zero_and_are_consecutive() -> None:
    for opts in (SMALL, SMALL.model_copy(update={"exclude_references": True})):
        chunks = chunk_document(sample(), opts)
        assert [c.chunk_id for c in chunks] == list(range(len(chunks)))


def test_pages_are_unique_sorted_and_cover_page_end() -> None:
    chunks = chunk_document(sample(), SMALL)
    for chunk in chunks:
        assert chunk.pages == sorted(set(chunk.pages))
    split = [c for c in chunks if "b0004" in c.block_ids]
    assert {p for c in split for p in c.pages} >= {1, 2}  # paragraph spans pages 1-2


def test_types_and_block_ids_are_unique_and_in_reading_order() -> None:
    doc = sample()
    order = {b.id: i for i, b in enumerate(doc.blocks)}
    types = {b.id: b.type for b in doc.blocks}
    for chunk in chunk_document(doc, SMALL):
        assert len(chunk.block_ids) == len(set(chunk.block_ids))
        assert chunk.block_ids == sorted(chunk.block_ids, key=order.__getitem__)
        assert chunk.types == list(dict.fromkeys(types[i] for i in chunk.block_ids))


def test_every_block_is_in_some_chunk_in_reading_order() -> None:
    doc = sample()
    chunks = chunk_document(doc, SMALL)
    seen = list(dict.fromkeys(i for c in chunks for i in c.block_ids))
    assert seen == [b.id for b in doc.blocks]


def test_caption_and_footnote_carry_their_own_ids() -> None:
    chunks = chunk_document(sample(), SMALL)
    with_table = next(c for c in chunks if "b0005" in c.block_ids)
    assert with_table.block_ids[with_table.block_ids.index("b0005") + 1] == "b0006"
    with_note = next(c for c in chunks if "b0007" in c.block_ids)
    assert "footnote" in with_note.types
    assert "[^1]: Catatan." in with_note.text


def test_chunks_validate_against_the_model() -> None:
    for chunk in chunk_document(sample(), SMALL):
        assert Chunk.model_validate(chunk.model_dump()) == chunk

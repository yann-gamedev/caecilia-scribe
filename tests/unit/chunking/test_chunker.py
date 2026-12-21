# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

from typing import Any

from caecilia_scribe.chunking.chunker import chunk_document, split_sentences
from caecilia_scribe.chunking.tokens import count_tokens
from caecilia_scribe.models import Chunk, ConvertOptions, TableCell, TableData
from tests.irbuild import heading, make_doc, para

OPTS = ConvertOptions()
SMALL = ConvertOptions(max_tokens=60, min_tokens=5)
NO_MERGE = ConvertOptions(min_tokens=1)  # isolates steps 1-4 from the merge of step 5


def table(rows: int, **kw: Any) -> dict[str, Any]:
    cells = [
        TableCell(row=r, col=c, text=f"isi sel {r} {c} panjang", is_header=r == 0)
        for r in range(rows)
        for c in range(3)
    ]
    return {"type": "table", "table": TableData(n_rows=rows, n_cols=3, cells=cells), **kw}


def sentence(i: int) -> str:
    return f"Kalimat nomor {i} menjelaskan struktur data linear secara ringkas."


def paths(chunks: list[Chunk]) -> list[list[str]]:
    return [c.section_path for c in chunks]


# --- 6.4: section_path and sections -------------------------------------------


def test_section_path_follows_the_heading_stack() -> None:
    doc = make_doc(
        heading("1. Pendahuluan", 2),
        para("A."),
        heading("2. Metode", 2),
        heading("2.1 Data", 3),
        para("B."),
        heading("2.1.1 Sampel", 4),
        para("C."),
        heading("2.2 Analisis", 3),
        para("D."),
        heading("3. Hasil", 2),
        para("E."),
    )
    assert paths(chunk_document(doc, NO_MERGE)) == [
        ["1. Pendahuluan"],
        ["2. Metode"],
        ["2. Metode", "2.1 Data"],
        ["2. Metode", "2.1 Data", "2.1.1 Sampel"],
        ["2. Metode", "2.2 Analisis"],
        ["3. Hasil"],
    ]


def test_every_heading_opens_a_section_and_title_is_not_in_the_path() -> None:
    doc = make_doc(
        {"type": "title", "text": "Judul Artikel", "level": 1},
        para("Penulis."),
        heading("ABSTRAK", 2),
        para("Ringkasan."),
    )
    chunks = chunk_document(doc, OPTS)
    assert paths(chunks) == [["_front"], ["ABSTRAK"]]
    assert chunks[0].text == "# Judul Artikel\n\nPenulis."
    assert chunks[0].role == "front_matter"
    assert chunks[1].role == "abstract"
    assert chunks[1].block_ids == ["b0003", "b0004"]


def test_heading_without_level_counts_as_level_two() -> None:
    doc = make_doc(heading("A", None), heading("A.1", 3), heading("B", None))
    assert paths(chunk_document(doc, NO_MERGE)) == [["A"], ["A", "A.1"], ["B"]]


def test_roles_are_computed_when_the_ir_has_none_without_changing_it() -> None:
    doc = make_doc(heading("DAFTAR PUSTAKA", 2), para("Budi. 2020."))
    assert [c.role for c in chunk_document(doc, OPTS)] == ["references"]
    assert "role" not in doc.blocks[0].meta


# --- 6.5: greedy split at block boundaries --------------------------------------


def test_small_section_is_one_chunk() -> None:
    doc = make_doc(heading("1. Bab", 2), para("Satu."), para("Dua."))
    chunks = chunk_document(doc, OPTS)
    assert len(chunks) == 1
    assert chunks[0].text == "## 1. Bab\n\nSatu.\n\nDua."
    assert chunks[0].types == ["heading", "paragraph"]


def test_long_section_is_split_greedily_at_block_boundaries() -> None:
    doc = make_doc(heading("1. Bab", 2), *(para(sentence(i)) for i in range(8)))
    chunks = chunk_document(doc, SMALL)
    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk.tokens <= SMALL.max_tokens
        assert not chunk.oversized
    # every paragraph lands in exactly one chunk, in order
    body_ids = [i for c in chunks for i in c.block_ids if i != "b0001"]
    assert body_ids == [f"b{i:04d}" for i in range(2, 10)]
    # greedy: adding the next block to a chunk would have broken the limit
    for current, following in zip(chunks, chunks[1:]):
        first_next = following.text.split("\n\n")[1]
        assert count_tokens(current.text + "\n\n" + first_next) > SMALL.max_tokens


def test_long_paragraph_is_split_at_sentence_boundaries() -> None:
    long_text = " ".join(sentence(i) for i in range(10))
    doc = make_doc(heading("1. Bab", 2), para(long_text))
    chunks = chunk_document(doc, SMALL)
    assert len(chunks) > 1
    assert all(c.tokens <= SMALL.max_tokens and not c.oversized for c in chunks)
    assert all(c.block_ids[-1] == "b0002" for c in chunks)
    rebuilt = " ".join(c.text.split("\n\n", 1)[1] for c in chunks)
    assert rebuilt == long_text


def test_table_is_never_split_and_marked_oversized() -> None:
    doc = make_doc(heading("1. Bab", 2), para("Pengantar."), table(30), para("Penutup."))
    chunks = chunk_document(doc, SMALL)
    tables = [c for c in chunks if "table" in c.types]
    assert len(tables) == 1
    assert tables[0].oversized
    assert tables[0].tokens > SMALL.max_tokens
    assert tables[0].types == ["table"]
    assert all(not c.oversized for c in chunks if c is not tables[0])


def test_formula_and_code_are_never_split() -> None:
    code = "\n".join(f"x{i} = hitung({i})  # langkah {i}" for i in range(40))
    formula = " + ".join(f"a_{i} b_{i}" for i in range(60))
    doc = make_doc(
        heading("1. Bab", 2), {"type": "code", "text": code}, {"type": "formula", "text": formula}
    )
    chunks = chunk_document(doc, SMALL)
    # the heading block goes with the first chunk, even an oversized one
    assert [c.types for c in chunks] == [["heading", "code"], ["formula"]]
    assert all(c.oversized for c in chunks)
    assert code in chunks[0].text and formula in chunks[1].text
    assert all(c.text.startswith("## 1. Bab\n\n") for c in chunks)


def test_sentence_longer_than_the_limit_is_oversized() -> None:
    giant = "Kata " * 120 + "akhir."
    chunks = chunk_document(make_doc(heading("1. Bab", 2), para(giant)), SMALL)
    assert [c.oversized for c in chunks] == [True]


def test_caption_travels_with_its_table() -> None:
    doc = make_doc(
        heading("1. Bab", 2),
        table(2),
        {"type": "caption", "text": "Tabel 1. Data", "meta": {"caption_of": "b0002"}},
    )
    chunk = chunk_document(doc, OPTS)[0]
    assert chunk.block_ids == ["b0001", "b0002", "b0003"]
    assert chunk.text.endswith("*Tabel 1. Data*")


def test_split_sentences_keeps_abbreviations_together() -> None:
    text = (
        "Menurut Budi dkk. Hasilnya baik. Lihat hlm. 5 dan No. 3 pada PT X Tbk. Lalu "
        "Smith et al. Menemukan hal serupa. Ditulis oleh J. Doe. Selesai!"
    )
    assert split_sentences(text) == [
        "Menurut Budi dkk. Hasilnya baik.",
        "Lihat hlm. 5 dan No. 3 pada PT X Tbk. Lalu Smith et al. Menemukan hal serupa.",
        "Ditulis oleh J. Doe.",
        "Selesai!",
    ]


def test_split_sentences_needs_a_capital_digit_quote_or_parenthesis_next() -> None:
    assert split_sentences('Satu. dua. "Tiga. (Empat. 5 lima.') == [
        "Satu. dua.",
        '"Tiga.',
        "(Empat.",
        "5 lima.",
    ]


def test_split_sentences_follows_the_spec_regex_after_closing_marks() -> None:
    # SPEC §8.2 splits only right after . ! or ?, not after a closing quote or parenthesis.
    assert split_sentences('Ia berkata "Selesai." Lalu pergi.') == [
        'Ia berkata "Selesai." Lalu pergi.'
    ]


# --- 6.6: every chunk starts with its section heading ----------------------------


def test_continuation_chunks_repeat_the_section_heading() -> None:
    doc = make_doc(heading("2.1 Data", 3), *(para(sentence(i)) for i in range(8)))
    chunks = chunk_document(doc, SMALL)
    assert len(chunks) > 1
    assert all(c.text.startswith("## 2.1 Data\n\n") for c in chunks)
    assert all(c.section_path == ["2.1 Data"] for c in chunks)
    # the heading block itself is listed once, in the first chunk
    assert chunks[0].block_ids[0] == "b0001"
    assert all("b0001" not in c.block_ids for c in chunks[1:])
    assert all(c.types[0] == "paragraph" for c in chunks[1:])


def test_heading_only_section_is_a_chunk_of_its_own() -> None:
    doc = make_doc(heading("2. Metode", 2), heading("2.1 Data", 3), para("Isi."))
    chunks = chunk_document(doc, NO_MERGE)  # step 5 would merge it into "2.1" (D-020)
    assert chunks[0].text == "## 2. Metode"
    assert chunks[1].text == "## 2.1 Data\n\nIsi."


def test_metadata_basics() -> None:
    doc = make_doc(
        heading("1. Bab", 2, page=2),
        para("Satu.", page=2),
        table(2, page=3, page_end=4),
    )
    chunk = chunk_document(doc, OPTS)[0]
    assert chunk.chunk_id == 0
    assert chunk.pages == [2, 3, 4]
    assert chunk.types == ["heading", "paragraph", "table"]
    assert chunk.tokens == count_tokens(chunk.text)


def test_output_is_deterministic() -> None:
    def build() -> list[Chunk]:
        doc = make_doc(heading("1. Bab", 2), *(para(sentence(i)) for i in range(8)), table(30))
        return chunk_document(doc, SMALL)

    assert [c.model_dump() for c in build()] == [c.model_dump() for c in build()]


def test_split_sentences_after_exclamation_and_question_marks() -> None:
    assert split_sentences("Hebat! Benarkah? Ya.") == ["Hebat!", "Benarkah?", "Ya."]

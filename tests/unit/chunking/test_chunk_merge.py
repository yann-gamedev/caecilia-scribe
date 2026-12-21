# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Steps 5-8 of SPEC §8.2: merging small chunks, `_front`, final token counts, references."""

from caecilia_scribe.chunking.chunker import chunk_document
from caecilia_scribe.chunking.tokens import count_tokens
from caecilia_scribe.models import ConvertOptions
from tests.irbuild import heading, make_doc, para

# min_tokens is high enough that a heading plus one short paragraph is "small".
OPTS = ConvertOptions(max_tokens=200, min_tokens=20)


def words(n: int) -> str:
    return " ".join(f"kata{i}" for i in range(n)) + "."


# --- 6.7: merging chunks smaller than min_tokens ----------------------------------


def test_small_chunk_merges_with_the_next_sibling() -> None:
    doc = make_doc(
        heading("1. Bab", 2),
        heading("1.1 Kecil", 3),
        para("Pendek."),
        heading("1.2 Besar", 3),
        para(words(40)),
    )
    chunks = chunk_document(doc, OPTS)
    # "1. Bab" joins its child "1.1 Kecil" (D-020), which is still small and joins "1.2 Besar".
    assert [c.section_path for c in chunks] == [["1. Bab", "1.1 Kecil"]]
    merged = chunks[0]
    assert merged.text == (f"## 1. Bab\n\n## 1.1 Kecil\n\nPendek.\n\n## 1.2 Besar\n\n{words(40)}")
    assert merged.block_ids == ["b0001", "b0002", "b0003", "b0004", "b0005"]
    assert merged.types == ["heading", "paragraph"]
    assert merged.tokens == count_tokens(merged.text)


def test_merging_repeats_while_the_chunk_stays_small() -> None:
    doc = make_doc(
        heading("A", 2),
        para("a."),
        heading("B", 2),
        para("b."),
        heading("C", 2),
        para("c."),
    )
    chunks = chunk_document(doc, OPTS)
    assert len(chunks) == 1
    assert chunks[0].text == "## A\n\na.\n\n## B\n\nb.\n\n## C\n\nc."
    assert chunks[0].section_path == ["A"]


def test_chunks_in_different_parent_sections_are_not_merged() -> None:
    # "1.1" (parent "1.") and "2." (no parent) do not share section_path[:-1].
    doc = make_doc(heading("1. Bab", 2), heading("1.1 Kecil", 3), para("x."), heading("2. Bab", 2))
    chunks = chunk_document(doc, OPTS)
    assert [c.section_path for c in chunks] == [["1. Bab", "1.1 Kecil"], ["2. Bab"]]


def test_parent_heading_chunk_merges_into_its_first_subsection() -> None:
    # D-020: the next chunk's section_path starts with the small chunk's path.
    doc = make_doc(heading("1. Bab", 2), heading("1.1 Isi", 3), para("x."))
    chunks = chunk_document(doc, OPTS)
    assert [c.text for c in chunks] == ["## 1. Bab\n\n## 1.1 Isi\n\nx."]
    assert chunks[0].section_path == ["1. Bab", "1.1 Isi"]


def test_parent_heading_merges_into_a_deeper_first_subsection() -> None:
    doc = make_doc(heading("2. Metode", 2), heading("2.1.1 Sampel", 4), para("x."))
    assert chunk_document(doc, OPTS)[0].section_path == ["2. Metode", "2.1.1 Sampel"]


def test_a_child_is_never_merged_back_into_a_parent_sibling() -> None:
    # "1.1" is small, but "2." is neither a sibling nor a subsection of it.
    doc = make_doc(
        heading("1. Bab", 2), para(words(40)), heading("1.1 Kecil", 3), heading("2. Bab", 2)
    )
    chunks = chunk_document(doc, OPTS)
    assert [c.section_path for c in chunks] == [["1. Bab"], ["1. Bab", "1.1 Kecil"], ["2. Bab"]]


def test_chunks_with_different_roles_are_never_merged() -> None:
    doc = make_doc(
        heading("5. Kesimpulan", 2),
        para("Singkat."),
        heading("DAFTAR PUSTAKA", 2),
        para("Budi. 2020."),
    )
    chunks = chunk_document(doc, OPTS)
    assert [c.role for c in chunks] == ["body", "references"]


def test_front_matter_is_never_merged_with_the_first_section() -> None:
    doc = make_doc({"type": "title", "text": "Judul", "level": 1}, heading("1. Bab", 2), para("x."))
    chunks = chunk_document(doc, OPTS)
    assert [c.section_path for c in chunks] == [["_front"], ["1. Bab"]]


def test_merge_never_exceeds_max_tokens() -> None:
    # B alone is 197 tokens; A + B would be 202 > max_tokens (200).
    doc = make_doc(heading("A", 2), para("a."), heading("B", 2), para(words(96)))
    chunks = chunk_document(doc, OPTS)
    assert len(chunks) == 2
    assert all(c.tokens <= OPTS.max_tokens for c in chunks)


def test_last_small_chunk_stays_alone() -> None:
    doc = make_doc(heading("A", 2), para(words(40)), heading("B", 2), para("b."))
    chunks = chunk_document(doc, OPTS)
    assert len(chunks) == 2
    assert chunks[1].tokens < OPTS.min_tokens


def test_sentences_of_a_long_paragraph_fill_the_current_chunk_first() -> None:
    # The paragraph does not fit after "Pendek.", so it is split; its first sentence still
    # fits in the chunk that holds "Pendek.", instead of starting a new chunk.
    sentences = [f"Kalimat {i} menjelaskan struktur data linear secara ringkas." for i in range(6)]
    small = ConvertOptions(max_tokens=60, min_tokens=5)
    doc = make_doc(heading("A", 2), para("Pendek."), para(" ".join(sentences)))
    chunks = chunk_document(doc, small)
    assert chunks[0].text.startswith(f"## A\n\nPendek.\n\n{sentences[0]}")
    assert all(c.tokens <= small.max_tokens for c in chunks)
    assert all(c.text.count("## A") == 1 for c in chunks)


def test_merged_pages_are_unique_and_sorted() -> None:
    doc = make_doc(
        heading("A", 2, page=3), para("a.", page=3), heading("B", 2, page=2), para("b.", page=4)
    )
    assert chunk_document(doc, OPTS)[0].pages == [2, 3, 4]


# --- 6.8: _front, token counts from final text, exclude_references ---------------


def test_content_before_the_first_heading_is_the_front_chunk() -> None:
    doc = make_doc(
        {"type": "title", "text": "Judul", "level": 1},
        para("Penulis¹, Universitas."),
        heading("ABSTRAK", 2),
        para(words(30)),
    )
    front = chunk_document(doc, OPTS)[0]
    assert front.section_path == ["_front"]
    assert front.role == "front_matter"
    assert front.text == "# Judul\n\nPenulis¹, Universitas."
    assert front.block_ids == ["b0001", "b0002"]


def test_document_without_headings_is_one_front_section() -> None:
    chunks = chunk_document(make_doc(para("a."), para("b.")), OPTS)
    assert [c.section_path for c in chunks] == [["_front"]]


def test_tokens_are_counted_on_the_final_text_including_the_heading() -> None:
    doc = make_doc(heading("1. Judul Bagian yang Cukup Panjang", 2), para(words(40)))
    chunk = chunk_document(doc, OPTS)[0]
    assert chunk.tokens == count_tokens(chunk.text)
    assert chunk.tokens > count_tokens(words(40))


def test_exclude_references_drops_reference_chunks_and_renumbers() -> None:
    specs = [
        heading("1. Pendahuluan", 2),
        para(words(40)),
        heading("DAFTAR PUSTAKA", 2),
        para(words(40)),
        heading("Buku", 3),
        para(words(40)),
        heading("LAMPIRAN", 2),
        para(words(40)),
    ]
    full = chunk_document(make_doc(*specs), OPTS)
    assert [c.role for c in full] == ["body", "references", "references", "appendix"]
    opts = OPTS.model_copy(update={"exclude_references": True})
    kept = chunk_document(make_doc(*specs), opts)
    assert [c.role for c in kept] == ["body", "appendix"]
    assert [c.chunk_id for c in kept] == [0, 1]

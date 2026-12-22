# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Tests for the benchmark's Markdown reader (bench/mdparse.py)."""

from mdparse import inline_plain, parse_blocks, parse_table, plain_text, split_front_matter


def test_front_matter_is_split_off() -> None:
    meta, body = split_front_matter('---\ntemplate: x\njournal: "J"\n---\n\n# A\n')
    assert meta == {"template": "x", "journal": "J"}
    assert body == "\n# A\n"


def test_front_matter_handles_bom_and_crlf() -> None:
    meta, body = split_front_matter("\ufeff---\r\na: 1\r\n---\r\nteks\r\n")
    assert meta == {"a": 1}
    assert body == "teks\n"


def test_text_without_front_matter_is_kept() -> None:
    assert split_front_matter("# A\n---\n") == ({}, "# A\n---\n")
    assert split_front_matter("---\n- a\n---\nb") == ({}, "---\n- a\n---\nb")


def test_inline_markdown_is_stripped() -> None:
    text = "**Tebal** dan _miring_, [tautan](http://x) ![Gambar 1. A](a.svg){width=60%} `kode`"
    assert inline_plain(text) == "Tebal dan miring, tautan Gambar 1. A kode"
    assert inline_plain("catatan[^1] <!-- image --> $x_i + y$") == "catatan x_i + y"
    assert inline_plain(r"a \* b \_ c") == "a * b _ c"
    assert inline_plain("snake_case tetap") == "snake_case tetap"


def test_blocks_by_kind() -> None:
    markdown = (
        "# Judul\n\nParagraf satu\nbaris dua.\n\n## 1. Bagian ##\n\n"
        "- butir satu\n- butir dua\n\n```python\nx = 1\n```\n\n"
        "| a | b |\n|---|---|\n| 1 | 2 |\n\n: Tabel 1. Data\n\n<!-- image -->\n"
    )
    blocks = parse_blocks(markdown)
    assert [(b.kind, b.level, b.text) for b in blocks] == [
        ("heading", 1, "Judul"),
        ("paragraph", 0, "Paragraf satu baris dua."),
        ("heading", 2, "1. Bagian"),
        ("paragraph", 0, "butir satu butir dua"),
        ("code", 0, "x = 1"),
        ("table", 0, "a b 1 2"),
        ("paragraph", 0, "Tabel 1. Data"),
    ]
    assert blocks[5].rows == (("a", "b"), ("1", "2"))


def test_plus_list_is_not_a_table() -> None:
    assert [b.kind for b in parse_blocks("+ butir\n+ butir lain\n")] == ["paragraph"]


def test_plain_text_collapses_everything() -> None:
    assert plain_text("---\nt: 1\n---\n# A\n\nb  c\n\n| d |\n|---|\n") == "A b c d"


def test_pipe_table_with_escaped_pipe() -> None:
    assert parse_table(["| a \\| b | c |", "|:--|--:|", "| **1** | 2 |"]) == (
        ("a | b", "c"),
        ("1", "2"),
    )


def test_grid_table_repeats_merged_cells() -> None:
    lines = [
        "+-------+--------+",
        "| A     | B      |",
        "|       +---+----+",
        "|       | x | y  |",
        "+=======+===+====+",
        "| 1     | 2      |",
        "+-------+---+----+",
    ]
    assert parse_table(lines) == (
        ("A", "B", "B"),
        ("A", "x", "y"),
        ("1", "2", "2"),
    )


def test_grid_table_multiline_cell() -> None:
    lines = ["+-----+-----+", "| sel | b   |", "| dua |     |", "+-----+-----+"]
    assert parse_table(lines) == (("sel dua", "b"),)


def test_line_starting_with_pipe_without_separator_is_text() -> None:
    # real Gemini output: a formula legend, not a table (GFM needs a |---| row)
    markdown = "S : Himpunan kasus\n\n|S| : Jumlah kasus dalam S\n|A| : Jumlah atribut\n"
    blocks = parse_blocks(markdown)
    assert [(b.kind, b.text) for b in blocks] == [
        ("paragraph", "S : Himpunan kasus"),
        ("paragraph", "|S| : Jumlah kasus dalam S |A| : Jumlah atribut"),
    ]


def test_pipe_table_needs_separator_as_second_line() -> None:
    assert [b.kind for b in parse_blocks("| a | b |\n| 1 | 2 |\n")] == ["paragraph"]
    assert [b.kind for b in parse_blocks("| a | b |\n|---|---|\n| 1 | 2 |\n")] == ["table"]

# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Tests for the benchmark metrics (bench/metrics.py, SPEC §10.5) on small known examples."""

import pytest
from metrics import (
    METRICS,
    heading_f1,
    kendall_tau,
    noise_patterns,
    noise_rate,
    order_score,
    score_all,
    table_cell_acc,
    text_sim,
)

PARAGRAPHS = {
    "A": "Kemampuan menulis merupakan keterampilan berbahasa yang sulit dikuasai siswa.",
    "B": "Penelitian ini memakai desain eksperimen semu dengan kelompok kontrol.",
    "C": "Data dikumpulkan melalui tes menulis sebelum dan sesudah perlakuan.",
    "D": "Hasilnya menunjukkan kenaikan skor yang signifikan pada kelompok eksperimen.",
}


def doc(*keys: str) -> str:
    return "\n\n".join(PARAGRAPHS[k] for k in keys) + "\n"


# text_sim ---------------------------------------------------------------------------------


def test_text_sim_known_values() -> None:
    assert text_sim("abcd", "abce") == pytest.approx(0.75)
    assert text_sim("abcd", "abcd") == 1.0
    assert text_sim("", "") == 1.0
    assert text_sim("", "abcd") == 0.0


def test_text_sim_ignores_markdown_whitespace_and_front_matter() -> None:
    gt = "---\ntemplate: single-column\n---\n# Judul\n\nSatu  dua\ntiga.\n"
    assert text_sim("## **Judul**\n\nSatu dua tiga.", gt) == 1.0


# heading_f1 -------------------------------------------------------------------------------


def test_heading_f1_known_value() -> None:
    output = "# A\n\n## B\n\n## X\n"
    gt = "# A\n\n## **b**\n\n### C\n\n## D\n"
    # hits 2 (A, B); precision 2/3, recall 2/4 -> F1 = 4/7
    assert heading_f1(output, gt) == pytest.approx(4 / 7)


def test_heading_f1_level_matters() -> None:
    assert heading_f1("## A\n", "# A\n") == 0.0


def test_heading_f1_counts_duplicates_once_each() -> None:
    # GT has one "A"; output repeats it: precision 1/2, recall 1 -> 2/3
    assert heading_f1("## A\n\n## A\n", "## A\n") == pytest.approx(2 / 3)


def test_heading_f1_without_headings() -> None:
    assert heading_f1("teks", "teks lain") == 1.0
    assert heading_f1("# A\n", "teks") == 0.0


# table_cell_acc ---------------------------------------------------------------------------

GT_TABLE = "| Nama | Nilai |\n|---|---|\n| Ani | 80 |\n| Budi | 75 |\n"


def test_table_cell_acc_known_value() -> None:
    output = "| Nama | Nilai |\n|---|---|\n| Ani | 80 |\n| Budi | 57 |\n"
    assert table_cell_acc(output, GT_TABLE) == pytest.approx(5 / 6)


def test_table_cell_acc_missing_rows_and_cells_count_as_wrong() -> None:
    output = "| Nama | Nilai |\n|---|---|\n| Ani |\n"
    assert table_cell_acc(output, GT_TABLE) == pytest.approx(3 / 6)


def test_table_cell_acc_aligns_rows_in_order() -> None:
    # a flattened two-row header: the header cells are wrong, data rows still line up
    gt = "| A | B |\n|---|---|\n| A | b |\n| 1 | 2 |\n| 3 | 4 |\n"
    output = "| A | B b |\n|---|---|\n| 1 | 2 |\n| 3 | 4 |\n"
    # matched: A (row 1 or 2), 1, 2, 3, 4 -> 5 of 8
    assert table_cell_acc(output, gt) == pytest.approx(5 / 8)


def test_table_cell_acc_alignment_keeps_order() -> None:
    swapped = "| Nama | Nilai |\n|---|---|\n| Budi | 75 |\n| Ani | 80 |\n"
    # rows cannot cross: the header and only one of the two swapped rows match
    assert table_cell_acc(swapped, GT_TABLE) == pytest.approx(4 / 6)


def test_table_cell_acc_is_mean_over_paired_tables() -> None:
    gt = GT_TABLE + "\nteks\n\n| Kota | Jarak |\n|---|---|\n| Solo | 60 km |\n"
    output = (
        "| Kota | Jarak |\n|---|---|\n| Solo | 60 km |\n\nteks\n\n"
        "| Nama | Nilai |\n|---|---|\n| Ani | 80 |\n| Budi | 57 |\n"
    )
    # pairing ignores order: (5/6 + 4/4) / 2
    assert table_cell_acc(output, gt) == pytest.approx((5 / 6 + 1) / 2)


def test_table_cell_acc_grid_gt_against_repeated_pipe_output() -> None:
    gt = (
        "+-----+-------+\n| A   | B     |\n|     +---+---+\n|     | x | y |\n"
        "+=====+===+===+\n| 1   | 2 | 3 |\n+-----+---+---+\n"
    )
    output = "| A | B | B |\n|---|---|---|\n| A | x | y |\n| 1 | 2 | 3 |\n"
    assert table_cell_acc(output, gt) == 1.0


def test_table_cell_acc_not_applicable_or_unpaired() -> None:
    assert table_cell_acc(GT_TABLE, "teks saja") is None
    assert table_cell_acc("teks saja", GT_TABLE) == 0.0
    assert table_cell_acc("| zz | qq |\n|---|---|\n| 99 | 00 |\n", GT_TABLE) == 0.0


# noise_rate -------------------------------------------------------------------------------

JOURNAL_GT = '---\ntemplate: two-column-journal\njournal: "Jurnal Contoh, Vol. 1"\n---\n\nisi\n'


def test_noise_rate_known_value() -> None:
    output = "Jurnal Contoh, Vol. 1\n\nTeks satu.\n\nHalaman 2\n\nTeks dua.\n"
    assert noise_rate(output, JOURNAL_GT) == pytest.approx(2 / 4)


def test_noise_rate_header_glued_to_text_or_slightly_different() -> None:
    output = (
        "JURNAL CONTOH, VOL. 1 Teks yang tertempel header.\n\n"
        "Jurnal Contoh Vol. 1\n\n## Halaman 3\n\nTeks bersih.\n"
    )
    assert noise_rate(output, JOURNAL_GT) == pytest.approx(3 / 4)


def test_noise_rate_footer_must_match_whole_line() -> None:
    gt = "---\ntemplate: single-column\n---\nisi\n"
    output = "12\n\nAda 12 siswa.\n\n- 3\n\n| 4 |\n|---|\n\n```\n5\n```\n"
    # "12" and the list item "3" are page numbers; table and code lines are not counted
    assert noise_rate(output, gt) == pytest.approx(2 / 3)


def test_noise_rate_clean_output_and_not_applicable() -> None:
    assert noise_rate("Teks bersih.\n", JOURNAL_GT) == 0.0
    assert noise_rate("", JOURNAL_GT) == 0.0
    assert noise_rate("Halaman 1\n", "# tanpa front matter\n") is None


def test_noise_patterns_from_front_matter() -> None:
    headers, footers = noise_patterns(
        {"header": ["Jurnal  A", ""], "footer": r"hlm\. \d+", "template": "long-table"}
    )
    assert headers == ["jurnal a"]
    assert [f.pattern for f in footers] == [r"hlm\. \d+", r"- ?\d+ ?-"]


# order_score ------------------------------------------------------------------------------


def test_kendall_tau_known_values() -> None:
    assert kendall_tau([0, 1, 2, 3]) == 1.0
    assert kendall_tau([3, 2, 1, 0]) == -1.0
    assert kendall_tau([1, 0, 2, 3]) == pytest.approx(4 / 6)


def test_order_score_known_values() -> None:
    gt = doc("A", "B", "C", "D")
    assert order_score(doc("A", "B", "C", "D"), gt) == 1.0
    assert order_score(doc("B", "A", "C", "D"), gt) == pytest.approx(4 / 6)
    assert order_score(doc("D", "C", "B", "A"), gt) == -1.0


def test_order_score_uses_fuzzy_pairs_only() -> None:
    gt = doc("A", "B", "C")
    noisy_b = PARAGRAPHS["B"].replace("semu", "sem u")
    output = "\n\n".join([PARAGRAPHS["C"], noisy_b, "Paragraf lain sama sekali.", PARAGRAPHS["A"]])
    # pairs: A->3, B->1, C->0 ; ranks [3, 1, 0] -> fully reversed
    assert order_score(output, gt) == -1.0


def test_order_score_not_applicable() -> None:
    assert order_score(doc("A"), doc("A")) is None
    assert order_score("Lain sekali.", doc("A", "B")) is None


# score_all --------------------------------------------------------------------------------


def test_score_all_returns_every_metric() -> None:
    scores = score_all(doc("A", "B"), doc("A", "B"))
    assert list(scores) == list(METRICS)
    assert scores == {
        "text_sim": 1.0,
        "heading_f1": 1.0,
        "table_cell_acc": None,
        "noise_rate": None,
        "order_score": 1.0,
    }

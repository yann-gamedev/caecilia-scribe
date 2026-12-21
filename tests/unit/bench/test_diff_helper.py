# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Tests for the AI-output comparison helper (bench/diff_helper.py)."""

from pathlib import Path

import diff_helper
import pytest
from diff_helper import Unit, align, compare, units, word_diff

P1 = "Penelitian ini bertujuan mengetahui pengaruh membaca terhadap kemampuan menulis siswa."
P2 = "Sampel penelitian terdiri atas 64 siswa dari dua sekolah dasar negeri di kota."
P3 = "Data dianalisis dengan uji-t sampel independen pada taraf signifikansi lima persen."


def test_units_split_headings_paragraphs_and_table_rows() -> None:
    markdown = "## 1. Pendahuluan\n\nteks\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n```\nx\n```\n"
    assert units(markdown) == [
        Unit("heading", "## 1. Pendahuluan"),
        Unit("paragraph", "teks"),
        Unit("table", "| a | b |"),
        Unit("table", "| 1 | 2 |"),
        Unit("code", "x"),
    ]


def test_word_diff() -> None:
    assert word_diff("a b c d", "a x c d e") == "a [-b-] {+x+} c d {+e+}"
    assert word_diff("sama", "sama") == "sama"


def test_align_keeps_order_and_skips_unrelated() -> None:
    reference = [Unit("paragraph", t) for t in (P1, P2, P3)]
    other = [Unit("paragraph", t) for t in (P1, "Sesuatu yang lain sama sekali.", P3)]
    assert align(reference, other) == {0: 0, 2: 2}
    # a swapped pair cannot both align
    assert len(align(reference[:2], [reference[1], reference[0]])) == 1


def test_compare_lists_only_disagreements() -> None:
    gemini = f"# Judul\n\n{P1}\n\n{P2}\n\n{P3}\n"
    chatgpt = f"# Judul\n\n{P1}\n\n{P2.replace('64', '46')}\n\n{P3}\n\nHalaman 3\n"
    claude = f"# Judul\n\n{P1}\n\n{P2}\n"
    text = compare("real-x", {"gemini": gemini, "chatgpt": chatgpt, "claude": claude})

    assert text.startswith("# Perbedaan output AI: real-x\n")
    assert "- Sistem: gemini, chatgpt, claude (acuan: gemini)" in text
    assert "- Bagian acuan: 4, berbeda: 2, hanya di sistem lain: 1" in text
    # P1 and the title agree everywhere and are not shown
    assert P1 not in text
    assert "### Paragraf — bagian 3, di bawah «Judul»" in text
    assert "- **chatgpt**: Sampel penelitian terdiri atas [-64-] {+46+} siswa" in text
    assert "- **claude**: _(sama dengan acuan)_" in text
    assert "### Paragraf — bagian 4, di bawah «Judul»" in text
    assert "- **claude**: _(tidak ada)_" in text
    assert "### Hanya di chatgpt — setelah bagian 4, di bawah «Judul»" in text
    assert "- **chatgpt** (paragraf): Halaman 3" in text


def test_compare_identical_outputs() -> None:
    text = compare("real-x", {"gemini": P1, "claude": P1})
    assert "berbeda: 0, hanya di sistem lain: 0" in text
    assert text.endswith("Semua sistem menulis isi yang sama.\n")


def test_place_names_the_heading_above_not_itself() -> None:
    text = compare("real-x", {"gemini": f"# Judul\n\n## Bab\n\n{P1}", "claude": P1})
    assert "### Judul — bagian 1\n" in text
    assert "### Judul — bagian 2, di bawah «Judul»" in text


def test_extra_unit_before_everything() -> None:
    text = compare("real-x", {"gemini": P1, "claude": f"Catatan pembuka.\n\n{P1}"})
    assert "### Hanya di claude — di awal dokumen" in text


MANIFEST = (
    "- id: syn-a\n  kind: synthetic\n- id: real-b\n  kind: real\n- id: real-c\n  kind: real\n"
)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "manifest.yaml").write_text(MANIFEST, encoding="utf-8")
    for system, text in {"gemini": P1, "chatgpt": f"```markdown\n{P2}\n```\n"}.items():
        path = tmp_path / "results" / system / "real-b.md"
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def test_main_writes_one_file_per_real_document(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert diff_helper.main(["--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert "OK     real-b" in out
    assert "LEWATI real-c: perlu hasil minimal dua sistem (ada 0)." in out
    report = (root / "results" / "_diff" / "real-b.md").read_text(encoding="utf-8")
    assert "- Sistem: gemini, chatgpt (acuan: gemini)" in report
    assert "```" not in report  # the chatgpt wrapper fence was removed
    assert not (root / "results" / "_diff" / "real-c.md").exists()
    assert not (root / "gt").exists()


def test_main_selected_ids_systems_and_out_dir(root: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / "lain"
    args = ["real-b", "--root", str(root), "--systems", "chatgpt,gemini", "--out-dir", str(out_dir)]
    assert diff_helper.main(args) == 0
    assert "(acuan: chatgpt)" in (out_dir / "real-b.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["zzz"], "id tidak ada di manifest: zzz"),
        (["--systems", "gpt"], "Sistem tidak dikenal"),
    ],
)
def test_main_errors(
    root: Path, capsys: pytest.CaptureFixture[str], args: list[str], message: str
) -> None:
    assert diff_helper.main(["--root", str(root), *args]) == 2
    assert message in capsys.readouterr().err


def test_main_without_real_documents(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "manifest.yaml").write_text("- id: syn-a\n  kind: synthetic\n", encoding="utf-8")
    assert diff_helper.main(["--root", str(tmp_path)]) == 2
    assert "belum punya dokumen nyata" in capsys.readouterr().err

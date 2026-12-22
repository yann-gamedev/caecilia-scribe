# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Tests for the benchmark report (bench/report.py) on a tiny fake benchmark folder."""

from pathlib import Path

import pytest
import report as bench_report

MANIFEST = (
    "- id: syn-a\n  kind: synthetic\n  features: [table, two_column]\n"
    "- id: syn-b\n  kind: synthetic\n  features: [two_column]\n"
    "- id: real-c\n  kind: real\n  features: [table]\n"
    "- id: real-d\n  kind: real\n"
)
GT = {
    "syn-a": "---\ntemplate: single-column\n---\n# A\n\n| x | y |\n|---|---|\n| 1 | 2 |\n",
    "syn-b": "# B\n\nabcd\n",
    "real-c": "# C\n\n| p | q |\n|---|---|\n| 3 | 4 |\n",
}
RESULTS = {
    "scribe": {
        "syn-a": "# A\n\n| x | y |\n|---|---|\n| 1 | 2 |\n",
        "syn-b": "# B\n\nabcd\n",
        "real-c": "# C\n\n| p | q |\n|---|---|\n| 3 | 5 |\n",
    },
    "docling_raw": {
        "syn-a": "## A\n\n1\n\n| x | y |\n|---|---|\n| 1 | 9 |\n",
        "syn-b": "## B\n\nabce\n",
    },
    "gemini": {"syn-b": "```markdown\n# B\n\nabcd\n```\n"},
}


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "manifest.yaml").write_text(MANIFEST, encoding="utf-8")
    for doc_id, text in GT.items():
        path = tmp_path / "gt" / f"{doc_id}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for system, docs in RESULTS.items():
        for doc_id, text in docs.items():
            path = tmp_path / "results" / system / f"{doc_id}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    (tmp_path / "results" / "lainnya").mkdir()
    return tmp_path


def make_report(root: Path, *args: str) -> str:
    assert bench_report.main(["--root", str(root), *args]) == 0
    return (root / "REPORT.md").read_text(encoding="utf-8")


def section(text: str, title: str) -> str:
    start = text.index(title)
    end = text.find("\n## ", start + 1)
    return text[start : end if end > 0 else None]


def test_mean_and_format() -> None:
    assert bench_report.mean([1.0, None, 0.5]) == 0.75
    assert bench_report.mean([None]) is None
    assert bench_report.fmt(None) == "—"
    assert bench_report.fmt(2 / 3) == "0.667"
    assert bench_report.metric_label("noise_rate") == "noise_rate ↓"


def test_available_systems_in_fixed_order(root: Path) -> None:
    assert bench_report.available_systems(root) == ["scribe", "docling_raw", "gemini"]


def test_header_counts_and_skipped(root: Path) -> None:
    text = make_report(root)
    assert text.startswith("# Laporan Benchmark Caecilia Scribe\n")
    assert "- Dokumen dinilai: 3 (sintetis 2, nyata 1)" in text
    assert "- Dokumen tanpa ground truth (dilewati): real-d" in text
    assert "- Sistem: scribe, docling_raw, gemini" in text


def test_system_table(root: Path) -> None:
    part = section(make_report(root), "## Skor per sistem")
    head = "| Sistem | Dokumen | text_sim ↑ | heading_f1 ↑ | table_cell_acc ↑ | noise_rate ↓ |"
    assert head in part
    # scribe: table_cell_acc mean(1, 3/4); noise_rate only syn-a has a footer -> 0
    assert "| scribe | 3 | " in part
    assert "| 0.875 | 0.000 |" in part
    # docling_raw: heading levels wrong (0), 3 of 4 cells right, and of its two lines in
    # syn-a ("A", "1") the "1" is a page number (0.5)
    assert "| docling_raw | 2 | " in part
    assert "| 0.000 | 0.750 | 0.500 |" in part
    # the gemini wrapper fence is removed before scoring
    assert "| gemini | 1 | 1.000 | 1.000 | — | — | — |" in part
    assert "- docling_raw: belum ada hasil untuk real-c" in part
    assert "- gemini: belum ada hasil untuk syn-a, real-c" in part


def test_feature_tables(root: Path) -> None:
    part = section(make_report(root), "## Rata-rata per fitur")
    table = part[part.index("### table_cell_acc ↑") :].split("\n\n")[1]
    assert table.splitlines() == [
        "| Fitur | Dokumen | scribe | docling_raw | gemini |",
        "|---|---|---|---|---|",
        "| *sintetis* | 2 | 1.000 | 0.750 | — |",
        "| *nyata* | 1 | 0.750 | — | — |",
        "| table | 2 | 0.875 | 0.750 | — |",
        "| two_column | 2 | 1.000 | 0.750 | — |",
    ]


def test_worst_documents_sorted_by_text_sim(root: Path) -> None:
    part = section(make_report(root), "## 5 dokumen terburuk")
    scribe = part[part.index("### scribe") : part.index("### docling_raw")]
    ids = [line.split(" | ")[0][2:] for line in scribe.splitlines() if line.startswith("| ")]
    assert ids[1:] == ["real-c", "syn-a", "syn-b"]


def test_all_scores_section(root: Path) -> None:
    part = section(make_report(root), "## Skor per dokumen")
    assert "### gemini" in part
    assert "| syn-b | 1.000 | 1.000 | — | — | — |" in part


def test_report_is_deterministic(root: Path) -> None:
    first = make_report(root)
    assert make_report(root) == first
    assert "\r" not in first


def test_selected_systems_and_out(root: Path, tmp_path: Path) -> None:
    out = tmp_path / "lain" / "R.md"
    assert bench_report.main(["--root", str(root), "--systems", "gemini", "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "- Sistem: gemini" in text
    assert "| scribe |" not in text


def test_errors_exit_2(root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert bench_report.main(["--root", str(root), "--systems", "gpt"]) == 2
    assert "Sistem tidak dikenal" in capsys.readouterr().err
    assert bench_report.main(["--root", str(root), "--systems", "chatgpt"]) == 2
    assert "belum ada hasil" in capsys.readouterr().err
    assert not (root / "REPORT.md").exists()
    assert bench_report.main(["--root", str(tmp_path / "kosong")]) == 2


def test_draft_ground_truth_is_listed(root: Path) -> None:
    assert "draf" not in make_report(root)
    gt = root / "gt" / "real-c.md"
    gt.write_text("---\nstatus: draft\n---\n" + GT["real-c"], encoding="utf-8")
    entries = bench_report.load_manifest(root / "manifest.yaml")
    assert bench_report.draft_ids(root, entries) == ["real-c"]
    text = make_report(root)
    assert "- Ground truth draf, belum diperiksa pemilik: real-c" in text

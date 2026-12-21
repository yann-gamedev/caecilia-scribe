# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Tests for the benchmark runner (bench/run.py) with fake systems; no Docling."""

from pathlib import Path

import pytest
import run as bench_run

MANIFEST = (
    "- id: syn-a\n  kind: synthetic\n- id: syn-b\n  kind: synthetic\n- id: real-c\n  kind: real\n"
)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "manifest.yaml").write_text(MANIFEST, encoding="utf-8")
    pdf_dir = tmp_path / "datasets" / "synthetic" / "pdf"
    pdf_dir.mkdir(parents=True)
    for doc_id in ("syn-a", "syn-b"):
        (pdf_dir / f"{doc_id}.pdf").write_bytes(b"%PDF-1.4 fake")
    return tmp_path


def fake_runner(name: str):
    def runner(pdf: Path) -> str:
        return f"# {name} {pdf.stem}\n\n\n"

    return runner


FAKES = {"scribe": fake_runner("scribe"), "docling_raw": fake_runner("raw")}


def read(root: Path, system: str, doc_id: str) -> str:
    return (root / "results" / system / f"{doc_id}.md").read_text(encoding="utf-8")


def test_runs_local_systems_and_skips_missing_pdfs(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert bench_run.main(["--root", str(root)], runners=FAKES) == 0
    assert read(root, "scribe", "syn-a") == "# scribe syn-a\n"
    assert read(root, "docling_raw", "syn-b") == "# raw syn-b\n"
    assert not (root / "results" / "scribe" / "real-c.md").exists()
    out = capsys.readouterr().out
    assert "OK     scribe syn-a" in out
    assert "LEWATI scribe real-c: PDF tidak ada" in out
    assert out.rstrip().endswith("Selesai.")


def test_selected_systems_and_ids(root: Path) -> None:
    args = ["--root", str(root), "--systems", "docling_raw", "--ids", "syn-b"]
    assert bench_run.main(args, runners=FAKES) == 0
    assert sorted(p.name for p in (root / "results").rglob("*.md")) == ["syn-b.md"]
    assert not (root / "results" / "scribe").exists()


def test_output_is_overwritten_with_unix_newlines(root: Path) -> None:
    target = root / "results" / "scribe" / "syn-a.md"
    target.parent.mkdir(parents=True)
    target.write_text("lama\n", encoding="utf-8")
    assert bench_run.main(["--root", str(root), "--systems", "scribe"], runners=FAKES) == 0
    assert target.read_bytes() == b"# scribe syn-a\n"


def test_failure_is_reported_and_others_continue(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def broken(pdf: Path) -> str:
        if pdf.stem == "syn-a":
            raise RuntimeError("rusak")
        return "ok\n"

    code = bench_run.main(["--root", str(root), "--systems", "scribe"], runners={"scribe": broken})
    assert code == 1
    assert read(root, "scribe", "syn-b") == "ok\n"
    err = capsys.readouterr().err
    assert "GAGAL  scribe syn-a: rusak" in err
    assert "1 kegagalan" in err


def test_external_systems_are_only_counted(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    saved = root / "results" / "gemini" / "syn-b.md"
    saved.parent.mkdir(parents=True)
    saved.write_text("isi\n", encoding="utf-8")

    def must_not_run(pdf: Path) -> str:
        raise AssertionError("external systems are never run")

    runners = {"scribe": must_not_run, "docling_raw": must_not_run}
    args = ["--root", str(root), "--systems", "gemini,claude"]
    assert bench_run.main(args, runners=runners) == 0
    out = capsys.readouterr().out
    assert "gemini: 1 dari 3 dokumen punya hasil (tidak dijalankan)." in out
    assert "  belum ada: syn-a, real-c" in out
    assert "claude: 0 dari 3 dokumen punya hasil" in out
    assert saved.read_text(encoding="utf-8") == "isi\n"


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--systems", "gpt"], "Sistem tidak dikenal: gpt"),
        (["--ids", "syn-a,zzz"], "Id tidak ada di manifest: zzz"),
    ],
)
def test_bad_arguments_exit_2(
    root: Path, capsys: pytest.CaptureFixture[str], args: list[str], message: str
) -> None:
    assert bench_run.main(["--root", str(root), *args], runners=FAKES) == 2
    assert message in capsys.readouterr().err


def test_missing_manifest_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert bench_run.main(["--root", str(tmp_path)], runners=FAKES) == 2
    assert "Manifest tidak ditemukan" in capsys.readouterr().err


def test_default_runners_cover_local_systems() -> None:
    assert set(bench_run.RUNNERS) == {"scribe", "docling_raw"}

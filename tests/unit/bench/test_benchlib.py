# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Tests for the benchmark's shared helpers (bench/benchlib.py)."""

from pathlib import Path

import pytest
from benchlib import (
    BENCH_DIR,
    BenchError,
    Entry,
    load_manifest,
    parse_systems,
    pdf_path,
    read_markdown,
    result_path,
    unwrap_fence,
)


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def test_real_manifest_loads() -> None:
    entries = load_manifest(BENCH_DIR / "manifest.yaml")
    assert [e.id for e in entries][:2] == ["syn-001", "syn-002"]
    assert [e.kind for e in entries if e.id.startswith("syn-")] == ["synthetic"] * 10
    assert [e.kind for e in entries if e.id.startswith("real-")] == ["real"] * 10
    # real documents are never redistributable unless a CC licence was found (SPEC §10.4)
    assert all(e.license for e in entries if e.kind == "real")
    # every real document can be traced back to where it was published (D-036)
    assert all(e.source_url for e in entries if e.kind == "real")
    assert "two_column" in entries[1].features


def test_manifest_fields(tmp_path: Path) -> None:
    manifest = write(
        tmp_path / "manifest.yaml",
        "- id: real-x\n  kind: real\n  license: CC BY 4.0\n  source_url: https://x\n"
        "  features: [table]\n- id: syn-x\n  kind: synthetic\n",
    )
    assert load_manifest(manifest) == [
        Entry("real-x", "real", ("table",), "CC BY 4.0", "https://x"),
        Entry("syn-x", "synthetic"),
    ]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("a: 1\n", "harus berupa daftar"),
        ("- kind: real\n", "tidak punya `id`"),
        ("- id: a\n  kind: real\n- id: a\n  kind: real\n", "Id ganda"),
        ("- id: a\n  kind: lain\n", "`kind` a"),
        ("- id: a\n  kind: real\n  features: x\n", "`features` a"),
        ("- id: [\n", "bukan YAML"),
    ],
)
def test_manifest_errors(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(BenchError, match=message):
        load_manifest(write(tmp_path / "manifest.yaml", text))


def test_missing_manifest(tmp_path: Path) -> None:
    with pytest.raises(BenchError, match="tidak ditemukan"):
        load_manifest(tmp_path / "manifest.yaml")


def test_paths(tmp_path: Path) -> None:
    assert pdf_path(tmp_path, Entry("syn-1", "synthetic")) == (
        tmp_path / "datasets" / "synthetic" / "pdf" / "syn-1.pdf"
    )
    assert pdf_path(tmp_path, Entry("real-1", "real")) == tmp_path / "datasets/real/real-1.pdf"
    assert result_path(tmp_path, "gemini", "a") == tmp_path / "results" / "gemini" / "a.md"


def test_parse_systems() -> None:
    assert parse_systems("scribe, docling_raw,scribe,") == ["scribe", "docling_raw"]
    with pytest.raises(BenchError, match="tidak dikenal: gpt"):
        parse_systems("gpt")
    with pytest.raises(BenchError, match="minimal satu"):
        parse_systems(" , ")


def test_read_markdown_bom_crlf_and_wrapper(tmp_path: Path) -> None:
    path = tmp_path / "a.md"
    path.write_bytes("\ufeff```markdown\r\n# Judul\r\n\r\nisi\r\n```\r\n".encode())
    assert read_markdown(path) == "# Judul\n\nisi\n"


def test_unwrap_fence_only_for_whole_markdown_block() -> None:
    assert unwrap_fence("```\n# A\n```\n") == "# A\n"
    assert unwrap_fence("~~~md\nA\n~~~") == "A\n"
    python = "```python\nx = 1\n```\n"
    assert unwrap_fence(python) == python
    partial = "```\nkode\n```\n\nteks sesudahnya\n"
    assert unwrap_fence(partial) == partial
    assert unwrap_fence("```") == "```"

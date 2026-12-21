# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""CLI `convert` (tasks 7.2-7.4): single file, options, folder mode. Uses a fake backend."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from caecilia_scribe.cli import app
from caecilia_scribe.errors import ParseError
from caecilia_scribe.models import ConvertOptions, Document
from caecilia_scribe.parsers import base
from tests.fakes import FakeBackend

IR_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "ir"
runner = CliRunner()


class ScriptedBackend(FakeBackend):
    """Fails for `rusak*.pdf`, warns for `peringatan*.pdf`, records the options it saw."""

    def __init__(self) -> None:
        super().__init__(IR_DIR / "references.json")
        self.options: list[ConvertOptions] = []

    def parse(self, path: Path, options: ConvertOptions) -> Document:
        self.options.append(options)
        if path.name.startswith("rusak"):
            raise ParseError(f"PDF rusak: {path.name}")
        doc = super().parse(path, options)
        if path.name.startswith("peringatan"):
            doc.warnings.append("Sebagian halaman PDF gagal diproses.")
        return doc


@pytest.fixture
def backend(monkeypatch: pytest.MonkeyPatch) -> ScriptedBackend:
    fake = ScriptedBackend()
    monkeypatch.setattr(base, "_BACKENDS", {**base._BACKENDS, "docling": lambda: fake})
    return fake


def make_pdf(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"%PDF-1.7\n")
    return path


def invoke(*args: str | Path):  # noqa: ANN201
    return runner.invoke(app, ["convert", *map(str, args)])


# --- 7.2: single file ---------------------------------------------------------------


def test_single_file_writes_markdown_next_to_the_input(
    backend: ScriptedBackend, tmp_path: Path
) -> None:
    pdf = make_pdf(tmp_path / "jurnal.pdf")
    result = invoke(pdf)
    assert result.exit_code == 0, result.output
    md = tmp_path / "jurnal.md"
    assert md.read_bytes().decode("utf-8").startswith("---\ntitle: ")
    assert b"\r\n" not in md.read_bytes()
    assert not (tmp_path / "jurnal.chunks.json").exists()


def test_single_file_with_chunks_writes_json_to_out(
    backend: ScriptedBackend, tmp_path: Path
) -> None:
    pdf = make_pdf(tmp_path / "in" / "jurnal.pdf")
    out = tmp_path / "hasil" / "baru"  # created when missing
    result = invoke(pdf, "--chunks", "-o", out)
    assert result.exit_code == 0, result.output
    assert (out / "jurnal.md").exists()
    data = json.loads((out / "jurnal.chunks.json").read_text(encoding="utf-8"))
    assert data["chunks"] and data["schema_version"] == "1.0"
    assert (out / "jurnal.chunks.json").read_bytes().endswith(b"}\n")
    assert not (tmp_path / "in" / "jurnal.md").exists()


def test_existing_output_is_skipped_without_overwrite(
    backend: ScriptedBackend, tmp_path: Path
) -> None:
    pdf = make_pdf(tmp_path / "jurnal.pdf")
    (tmp_path / "jurnal.md").write_text("lama\n", encoding="utf-8")
    result = invoke(pdf)
    assert result.exit_code == 0
    assert "Dilewati: jurnal.pdf" in result.output
    assert (tmp_path / "jurnal.md").read_text(encoding="utf-8") == "lama\n"
    assert backend.options == []  # not even parsed

    result = invoke(pdf, "--overwrite")
    assert result.exit_code == 0
    assert (tmp_path / "jurnal.md").read_text(encoding="utf-8") != "lama\n"


def test_only_missing_outputs_are_written_without_overwrite(
    backend: ScriptedBackend, tmp_path: Path
) -> None:
    pdf = make_pdf(tmp_path / "jurnal.pdf")
    (tmp_path / "jurnal.md").write_text("lama\n", encoding="utf-8")
    result = invoke(pdf, "--chunks")
    assert result.exit_code == 0, result.output
    assert (tmp_path / "jurnal.md").read_text(encoding="utf-8") == "lama\n"
    assert (tmp_path / "jurnal.chunks.json").exists()


def test_invalid_input_exits_with_2(backend: ScriptedBackend, tmp_path: Path) -> None:
    result = invoke(tmp_path / "tidak-ada.pdf")
    assert result.exit_code == 2
    assert "tidak ditemukan" in result.output


def test_parse_failure_of_a_single_file_exits_with_2(
    backend: ScriptedBackend, tmp_path: Path
) -> None:
    result = invoke(make_pdf(tmp_path / "rusak.pdf"))
    assert result.exit_code == 2
    assert "PDF rusak" in result.output
    assert not (tmp_path / "rusak.md").exists()


# --- 7.3: options -----------------------------------------------------------------


def test_options_reach_convert(backend: ScriptedBackend, tmp_path: Path) -> None:
    pdf = make_pdf(tmp_path / "jurnal.pdf")
    result = invoke(
        pdf,
        "--chunks",
        "--max-tokens",
        "300",
        "--min-tokens",
        "20",
        "--exclude-references",
        "--page-markers",
        "--no-front-matter",
        "--disable-rule",
        "hyphenation",
        "--disable-rule",
        "headings",
        "--max-pages",
        "50",
    )
    assert result.exit_code == 0, result.output
    assert backend.options[-1] == ConvertOptions(
        chunks=True,
        max_tokens=300,
        min_tokens=20,
        exclude_references=True,
        page_markers=True,
        front_matter=False,
        disabled_rules=["hyphenation", "headings"],
        max_pages=50,
    )
    md = (tmp_path / "jurnal.md").read_text(encoding="utf-8")
    assert md.startswith("<!-- page: 1 -->")
    data = json.loads((tmp_path / "jurnal.chunks.json").read_text(encoding="utf-8"))
    assert all(c["role"] != "references" for c in data["chunks"])


def test_default_options(backend: ScriptedBackend, tmp_path: Path) -> None:
    assert invoke(make_pdf(tmp_path / "jurnal.pdf")).exit_code == 0
    assert backend.options[-1] == ConvertOptions()


@pytest.mark.parametrize(
    "args",
    [
        ["--min-tokens", "900"],  # min_tokens >= max_tokens
        ["--max-tokens", "0"],
        ["--disable-rule", "bukan_aturan"],
    ],
)
def test_invalid_option_values_exit_with_2_before_parsing(
    backend: ScriptedBackend, tmp_path: Path, args: list[str]
) -> None:
    result = invoke(make_pdf(tmp_path / "jurnal.pdf"), *args)
    assert result.exit_code == 2
    assert "Traceback" not in result.output
    assert backend.options == []


def test_warnings_are_shown(backend: ScriptedBackend, tmp_path: Path) -> None:
    result = invoke(make_pdf(tmp_path / "peringatan.pdf"))
    assert result.exit_code == 0
    assert "Peringatan: Sebagian halaman PDF gagal diproses." in result.output


def test_strict_turns_a_warning_into_a_failure(backend: ScriptedBackend, tmp_path: Path) -> None:
    result = invoke(make_pdf(tmp_path / "peringatan.pdf"), "--strict")
    assert result.exit_code == 1
    assert not (tmp_path / "peringatan.md").exists()


def test_verbose_is_accepted(backend: ScriptedBackend, tmp_path: Path) -> None:
    assert invoke(make_pdf(tmp_path / "jurnal.pdf"), "-v").exit_code == 0
    assert invoke(make_pdf(tmp_path / "lain.pdf"), "--verbose").exit_code == 0


# --- 7.4: folder mode -------------------------------------------------------------


def test_folder_converts_every_pdf_and_reports_a_summary(
    backend: ScriptedBackend, tmp_path: Path
) -> None:
    make_pdf(tmp_path / "a.pdf")
    make_pdf(tmp_path / "B.PDF")
    make_pdf(tmp_path / "rusak.pdf")
    (tmp_path / "catatan.txt").write_text("bukan pdf", encoding="utf-8")
    make_pdf(tmp_path / "sub" / "c.pdf")
    (tmp_path / "a.md").write_text("lama\n", encoding="utf-8")

    result = invoke(tmp_path)
    assert result.exit_code == 1  # one file failed
    assert (tmp_path / "B.md").exists()
    assert not (tmp_path / "sub" / "c.md").exists()  # not recursive
    assert (tmp_path / "a.md").read_text(encoding="utf-8") == "lama\n"
    assert "1 berhasil, 1 dilewati, 1 gagal" in result.output
    assert "rusak.pdf" in result.output


def test_one_failure_does_not_stop_the_other_files(
    backend: ScriptedBackend, tmp_path: Path
) -> None:
    make_pdf(tmp_path / "a.pdf")  # sorted order: a, rusak, z
    make_pdf(tmp_path / "rusak.pdf")
    make_pdf(tmp_path / "z.pdf")
    result = invoke(tmp_path)
    assert result.exit_code == 1
    assert (tmp_path / "a.md").exists() and (tmp_path / "z.md").exists()


def test_recursive_folder_mirrors_subfolders_into_out(
    backend: ScriptedBackend, tmp_path: Path
) -> None:
    src = tmp_path / "masuk"
    make_pdf(src / "a.pdf")
    make_pdf(src / "x" / "dok.pdf")
    make_pdf(src / "y" / "dok.pdf")
    out = tmp_path / "keluar"
    result = invoke(src, "--recursive", "-o", out)
    assert result.exit_code == 0, result.output
    assert (out / "a.md").exists()
    assert (out / "x" / "dok.md").exists()
    assert (out / "y" / "dok.md").exists()
    assert "3 berhasil, 0 dilewati, 0 gagal" in result.output


def test_folder_without_pdfs_exits_with_2(backend: ScriptedBackend, tmp_path: Path) -> None:
    result = invoke(tmp_path)
    assert result.exit_code == 2
    assert "Tidak ada file PDF" in result.output


def test_strict_in_folder_mode_counts_warnings_as_failures(
    backend: ScriptedBackend, tmp_path: Path
) -> None:
    make_pdf(tmp_path / "a.pdf")
    make_pdf(tmp_path / "peringatan.pdf")
    result = invoke(tmp_path, "--strict")
    assert result.exit_code == 1
    assert "1 berhasil, 0 dilewati, 1 gagal" in result.output


# --- internal errors ----------------------------------------------------------------


class ExplodingBackend(ScriptedBackend):
    def parse(self, path: Path, options: ConvertOptions) -> Document:
        if path.name.startswith("meledak"):
            raise RuntimeError("bug di backend")
        return super().parse(path, options)


@pytest.fixture
def exploding(monkeypatch: pytest.MonkeyPatch) -> ExplodingBackend:
    fake = ExplodingBackend()
    monkeypatch.setattr(base, "_BACKENDS", {**base._BACKENDS, "docling": lambda: fake})
    return fake


def test_internal_error_on_a_single_file_exits_with_3(
    exploding: ExplodingBackend, tmp_path: Path
) -> None:
    pdf = make_pdf(tmp_path / "meledak.pdf")
    result = invoke(pdf)
    assert result.exit_code == 3
    assert "kesalahan internal (RuntimeError)" in result.output
    assert "Traceback" not in result.output
    assert "--verbose" in result.output

    verbose = invoke(pdf, "-v")
    assert verbose.exit_code == 3
    assert "Traceback" in verbose.output and "bug di backend" in verbose.output


def test_internal_error_in_folder_mode_does_not_stop_the_batch(
    exploding: ExplodingBackend, tmp_path: Path
) -> None:
    make_pdf(tmp_path / "a.pdf")
    make_pdf(tmp_path / "meledak.pdf")
    make_pdf(tmp_path / "z.pdf")
    result = invoke(tmp_path)
    assert result.exit_code == 1
    assert "2 berhasil, 0 dilewati, 1 gagal" in result.output


def test_options_error_message_for_other_fields() -> None:
    from pydantic import ValidationError

    from caecilia_scribe.cli import _options_error

    with pytest.raises(ValidationError) as info:
        ConvertOptions(tokenizer="")
    assert _options_error(info.value) == "Opsi tidak valid: Nilai tokenizer tidak valid."

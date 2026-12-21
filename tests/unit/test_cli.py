# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""CLI `convert` (tasks 7.2-7.4): single file, options, folder mode. Uses a fake backend."""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import warnings
from importlib import metadata
from pathlib import Path

import pytest
from typer.testing import CliRunner

from caecilia_scribe import __version__
from caecilia_scribe.cli import app
from caecilia_scribe.errors import EncryptedPdfError, ParseError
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


# --- 7.5: exit codes ----------------------------------------------------------------


class RefusingBackend(ScriptedBackend):
    """`kunci*.pdf` is encrypted; `tebal*.pdf` has too many pages."""

    def parse(self, path: Path, options: ConvertOptions) -> Document:
        if path.name.startswith("kunci"):
            raise EncryptedPdfError(f"PDF terenkripsi: {path.name}")
        doc = super().parse(path, options)
        if path.name.startswith("tebal"):
            doc.page_count = 999
        return doc


@pytest.fixture
def refusing(monkeypatch: pytest.MonkeyPatch) -> RefusingBackend:
    fake = RefusingBackend()
    monkeypatch.setattr(base, "_BACKENDS", {**base._BACKENDS, "docling": lambda: fake})
    return fake


@pytest.mark.parametrize(
    ("name", "args", "code"),
    [
        ("jurnal.pdf", [], 0),
        ("kunci.pdf", [], 2),  # encrypted
        ("tebal.pdf", [], 2),  # over --max-pages
        ("rusak.pdf", [], 2),  # unreadable
        ("peringatan.pdf", [], 0),  # a warning alone is not a failure
        ("peringatan.pdf", ["--strict"], 1),
        ("jurnal.pdf", ["--tidak-ada-opsi"], 2),  # usage error
    ],
)
def test_exit_codes_for_a_single_file(
    refusing: RefusingBackend, tmp_path: Path, name: str, args: list[str], code: int
) -> None:
    result = invoke(make_pdf(tmp_path / name), *args)
    assert result.exit_code == code, result.output


def test_missing_folder_exits_with_2(refusing: RefusingBackend, tmp_path: Path) -> None:
    result = invoke(tmp_path / "tidak-ada")
    assert result.exit_code == 2
    assert "tidak ditemukan" in result.output


def test_folder_where_every_file_fails_exits_with_1(
    refusing: RefusingBackend, tmp_path: Path
) -> None:
    make_pdf(tmp_path / "kunci.pdf")
    make_pdf(tmp_path / "rusak.pdf")
    result = invoke(tmp_path)
    assert result.exit_code == 1
    assert "0 berhasil, 0 dilewati, 2 gagal" in result.output


def test_folder_with_only_skipped_files_exits_with_0(
    refusing: RefusingBackend, tmp_path: Path
) -> None:
    make_pdf(tmp_path / "a.pdf")
    (tmp_path / "a.md").write_text("lama\n", encoding="utf-8")
    assert invoke(tmp_path).exit_code == 0


# --- 7.6: quiet by default, technical details with --verbose -------------------------


class NoisyBackend(ScriptedBackend):
    """Talks the way Docling and its libraries do: logging, warnings, env-driven bars."""

    def __init__(self) -> None:
        super().__init__()
        self.progress_env: list[str | None] = []

    def parse(self, path: Path, options: ConvertOptions) -> Document:
        self.progress_env.append(os.environ.get("HF_HUB_DISABLE_PROGRESS_BARS"))
        logging.getLogger("docling.pipeline").warning("detail teknis dari docling")
        warnings.warn("field ini usang", DeprecationWarning, stacklevel=1)
        return super().parse(path, options)


@pytest.fixture
def noisy(monkeypatch: pytest.MonkeyPatch) -> NoisyBackend:
    monkeypatch.delenv("HF_HUB_DISABLE_PROGRESS_BARS", raising=False)
    fake = NoisyBackend()
    monkeypatch.setattr(base, "_BACKENDS", {**base._BACKENDS, "docling": lambda: fake})
    return fake


def test_library_output_is_hidden_by_default(noisy: NoisyBackend, tmp_path: Path) -> None:
    result = invoke(make_pdf(tmp_path / "jurnal.pdf"))
    assert result.exit_code == 0
    assert "detail teknis" not in result.output
    assert "usang" not in result.output
    assert noisy.progress_env == ["1"]
    assert result.output.strip() == "Berhasil: jurnal.pdf -> jurnal.md"


def test_verbose_shows_library_output_and_timings(noisy: NoisyBackend, tmp_path: Path) -> None:
    result = invoke(make_pdf(tmp_path / "jurnal.pdf"), "--verbose")
    assert result.exit_code == 0
    assert "docling.pipeline: detail teknis dari docling" in result.output
    assert "usang" in result.output
    assert noisy.progress_env == [None]
    assert re.search(r"Berhasil: jurnal\.pdf -> .*jurnal\.md \(\d+,\d dtk\)", result.output)


def test_quiet_mode_is_undone_after_the_command(noisy: NoisyBackend, tmp_path: Path) -> None:
    disabled_before = logging.root.manager.disable
    handlers_before = list(logging.root.handlers)
    filters_before = list(warnings.filters)
    invoke(make_pdf(tmp_path / "a.pdf"))
    invoke(make_pdf(tmp_path / "b.pdf"), "-v")
    assert logging.root.manager.disable == disabled_before
    assert logging.root.handlers == handlers_before
    assert warnings.filters == filters_before
    assert "HF_HUB_DISABLE_PROGRESS_BARS" not in os.environ


def test_user_set_progress_env_is_respected(
    noisy: NoisyBackend, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HF_HUB_DISABLE_PROGRESS_BARS", "0")
    invoke(make_pdf(tmp_path / "a.pdf"))
    assert noisy.progress_env == ["0"]


# --- 7.7: info ----------------------------------------------------------------------


def test_info_shows_versions_backend_and_model_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DOCLING_ARTIFACTS_PATH", str(tmp_path / "model"))
    result = runner.invoke(app, ["info"])
    assert result.exit_code == 0
    lines = result.output.splitlines()
    assert lines[0] == f"caecilia-scribe {__version__}"
    assert "Backend: docling" in lines
    assert f"Docling: {metadata.version('docling')}" in lines
    assert f"Lokasi model Docling: {tmp_path / 'model'} (belum ada)" in lines


def test_info_does_not_import_docling() -> None:
    # A fresh interpreter: Docling is slow to import and `info` must stay fast.
    code = (
        "import sys; from typer.testing import CliRunner; from caecilia_scribe.cli import app; "
        "r = CliRunner().invoke(app, ['info']); assert r.exit_code == 0, r.output; "
        "print(any(m == 'docling' or m.startswith('docling.') for m in sys.modules))"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "False"


def test_info_falls_back_to_the_hugging_face_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    from huggingface_hub import constants

    monkeypatch.delenv("DOCLING_ARTIFACTS_PATH", raising=False)
    result = runner.invoke(app, ["info"])
    assert f"Lokasi model Docling: {Path(constants.HF_HUB_CACHE)}" in result.output


def test_version_flag() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.output == f"caecilia-scribe {__version__}\n"


def test_info_without_docling_or_hugging_face(monkeypatch: pytest.MonkeyPatch) -> None:
    from caecilia_scribe.parsers import docling_info

    def missing(name: str) -> str:
        raise metadata.PackageNotFoundError(name)

    monkeypatch.setattr(docling_info.metadata, "version", missing)
    monkeypatch.delenv("DOCLING_ARTIFACTS_PATH", raising=False)
    monkeypatch.setitem(sys.modules, "huggingface_hub", None)  # import fails
    result = runner.invoke(app, ["info"])
    assert "Docling: tidak terpasang" in result.output
    assert "Lokasi model Docling: tidak diketahui" in result.output


def test_progress_bars_of_an_already_imported_transformers_are_switched_off(
    noisy: NoisyBackend, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []

    class FakeTransformersLogging:
        @staticmethod
        def disable_progress_bar() -> None:
            calls.append("off")

    monkeypatch.setitem(sys.modules, "transformers.utils.logging", FakeTransformersLogging)
    invoke(make_pdf(tmp_path / "a.pdf"))
    assert calls == ["off"]
    invoke(make_pdf(tmp_path / "b.pdf"), "-v")
    assert calls == ["off"]  # verbose leaves them on


# --- 7.8 / 7.9: folder overwrite, paths with spaces and non-ASCII characters ---------


def test_overwrite_in_folder_mode(backend: ScriptedBackend, tmp_path: Path) -> None:
    make_pdf(tmp_path / "a.pdf")
    make_pdf(tmp_path / "b.pdf")
    (tmp_path / "a.md").write_text("lama\n", encoding="utf-8")
    result = invoke(tmp_path, "--overwrite")
    assert result.exit_code == 0
    assert "2 berhasil, 0 dilewati, 0 gagal" in result.output
    assert (tmp_path / "a.md").read_text(encoding="utf-8") != "lama\n"


UNUSUAL_NAME = "Jurnal Ilmiah – Edisi 2 (Ğüç ñ 日本).pdf"


def test_single_file_with_spaces_and_non_ascii_in_its_path(
    backend: ScriptedBackend, tmp_path: Path
) -> None:
    pdf = make_pdf(tmp_path / "Folder Uji – Ä" / UNUSUAL_NAME)
    out = tmp_path / "Hasil Ölçüm"
    result = invoke(pdf, "--chunks", "-o", out)
    assert result.exit_code == 0, result.output
    stem = UNUSUAL_NAME.removesuffix(".pdf")
    assert (out / f"{stem}.md").exists()
    assert (out / f"{stem}.chunks.json").exists()
    assert f"Berhasil: {UNUSUAL_NAME}" in result.output


def test_folder_with_spaces_and_non_ascii_names(backend: ScriptedBackend, tmp_path: Path) -> None:
    src = tmp_path / "Kumpulan Jurnal – 2026"
    make_pdf(src / UNUSUAL_NAME)
    make_pdf(src / "Sub Folder é" / "Makalah ı.pdf")
    result = invoke(src, "--recursive")
    assert result.exit_code == 0, result.output
    assert (src / UNUSUAL_NAME.replace(".pdf", ".md")).exists()
    assert (src / "Sub Folder é" / "Makalah ı.md").exists()


def run_with_legacy_encoding(*args: str | Path) -> subprocess.CompletedProcess[bytes]:
    # Windows without UTF-8 mode writes redirected output as cp1252, which cannot encode
    # "Ğ" or "日本". PYTHONIOENCODING reproduces that on every OS.
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    code = "import sys; from caecilia_scribe.cli import app; sys.argv[0] = 'cs'; app()"
    return subprocess.run(
        [sys.executable, "-c", code, *map(str, args)], capture_output=True, env=env
    )


def test_stdout_never_crashes_on_a_legacy_console_encoding(tmp_path: Path) -> None:
    pdf = make_pdf(tmp_path / "Jurnal – Ğüç 日本.pdf")
    pdf.with_suffix(".md").write_text("lama\n", encoding="utf-8")  # skipped: no parsing
    done = run_with_legacy_encoding("convert", pdf)
    assert done.returncode == 0, done.stderr.decode("cp1252", "replace")
    # "–", "ü" and "ç" exist in cp1252; "Ğ" and "日本" become "?"
    assert "Dilewati: Jurnal – ?üç ??.pdf" in done.stdout.decode("cp1252")


def test_stderr_uses_the_same_replacement(tmp_path: Path) -> None:
    done = run_with_legacy_encoding("convert", tmp_path / "Jurnal – Ğüç 日本.pdf")
    assert done.returncode == 2
    stderr = done.stderr.decode("cp1252")
    assert "File atau folder tidak ditemukan" in stderr
    assert "Jurnal – ?üç ??.pdf" in stderr

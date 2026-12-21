# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Command-line interface for Caecilia Scribe (user messages in Indonesian, SPEC §9.2).

`caecilia-scribe convert INPUT` converts one PDF or every PDF in a folder (D-023):

- outputs are `<name>.md` and, with `--chunks`, `<name>.chunks.json`, written to `--out` or
  next to the PDF; in folder mode `--out` mirrors the input's subfolders, so two PDFs with
  the same name in different subfolders never overwrite each other;
- without `--overwrite` an existing output is never replaced: a PDF whose requested outputs
  all exist is skipped before it is parsed, and otherwise only the missing outputs are written;
- with `--strict` a PDF that produced warnings counts as failed and nothing is written for it;
- option values are checked before any PDF is parsed.

Exit codes (SPEC §9.2): 0 all converted or skipped; 1 at least one PDF failed (in folder
mode, or a single PDF rejected by `--strict`); 2 invalid input or options, or a single PDF
that cannot be read; 3 internal error. Click's own usage errors (unknown option) also exit 2.

User messages are Indonesian. Without `--verbose` the output of Docling and the libraries
under it is hidden while a command runs (D-024): log records, Python warnings, and the
Hugging Face / transformers progress bars (`Loading weights ...`). `--verbose` shows them,
with tracebacks, full output paths and the time per PDF. Every switch is undone when the
command ends.

Characters the console cannot encode are printed as "?" (D-025): on Windows without UTF-8
mode, redirected or piped output is cp1252, and a PDF named "Ğüç 日本.pdf" would otherwise
crash the CLI. The stream encoding itself is kept, because PowerShell decodes a program's
output with the console code page.
"""

from __future__ import annotations

import logging
import os
import sys
import time
import traceback
import warnings
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional

import typer
from pydantic import ValidationError

from caecilia_scribe import __version__
from caecilia_scribe.api import convert
from caecilia_scribe.errors import InvalidInputError, ScribeError
from caecilia_scribe.models import ConvertOptions, ConvertResult
from caecilia_scribe.parsers import docling_info
from caecilia_scribe.postprocess.pipeline import validate_rule_ids

DEFAULT_BACKEND = "docling"

EXIT_OK = 0
EXIT_PARTIAL = 1
EXIT_INVALID = 2
EXIT_INTERNAL = 3

# Read by huggingface_hub (and so transformers) when it is imported: Docling imports both
# lazily, on the first conversion, so setting it at the start of a command is early enough.
PROGRESS_BARS_ENV = "HF_HUB_DISABLE_PROGRESS_BARS"
VERBOSE_LOG_FORMAT = "%(name)s: %(message)s"

MARKDOWN_SUFFIX = ".md"
CHUNKS_SUFFIX = ".chunks.json"

# ConvertOptions field -> CLI flag, for Indonesian validation messages.
_FLAGS = {
    "max_tokens": "--max-tokens",
    "min_tokens": "--min-tokens",
    "max_pages": "--max-pages",
}

app = typer.Typer(
    name="caecilia-scribe",
    help="Konversi PDF menjadi Markdown yang siap dibaca AI.",
    no_args_is_help=True,
    add_completion=False,
)


class Outcome(str, Enum):
    CONVERTED = "berhasil"
    SKIPPED = "dilewati"
    FAILED = "gagal"


@dataclass(frozen=True)
class Job:
    """One PDF and the folder its outputs go to."""

    pdf: Path
    out_dir: Path

    def outputs(self, chunks: bool) -> list[Path]:
        stem = self.pdf.stem
        paths = [self.out_dir / f"{stem}{MARKDOWN_SUFFIX}"]
        if chunks:
            paths.append(self.out_dir / f"{stem}{CHUNKS_SUFFIX}")
        return paths


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"caecilia-scribe {__version__}")
        raise typer.Exit()


def _tolerant_streams() -> None:
    """Print unencodable characters as "?" instead of raising UnicodeEncodeError."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(errors="replace")


@app.callback()
def main(
    version: bool = typer.Option(
        False,
        "--version",
        help="Tampilkan versi lalu keluar.",
        callback=_version_callback,
        is_eager=True,
    ),
) -> None:
    """Konversi PDF menjadi Markdown yang siap dibaca AI."""
    _tolerant_streams()


def _disable_loaded_progress_bars() -> None:
    # If transformers was imported before this command (an embedding program, a second run),
    # its progress-bar switch is already set; turn it off directly.
    module = sys.modules.get("transformers.utils.logging")
    if module is not None:
        module.disable_progress_bar()


@contextmanager
def _output_mode(verbose: bool) -> Iterator[None]:
    """Hide (or, with --verbose, show) library output while a command runs."""
    disabled_before = logging.root.manager.disable
    level_before = logging.root.level
    env_before = os.environ.get(PROGRESS_BARS_ENV)
    handler: logging.Handler | None = None
    with warnings.catch_warnings():
        if verbose:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter(VERBOSE_LOG_FORMAT))
            logging.root.addHandler(handler)
            logging.root.setLevel(logging.INFO)
            warnings.simplefilter("default")
            logging.captureWarnings(True)
        else:
            logging.disable(logging.CRITICAL)
            warnings.simplefilter("ignore")
            if env_before is None:
                os.environ[PROGRESS_BARS_ENV] = "1"
            _disable_loaded_progress_bars()
        try:
            yield
        finally:
            logging.disable(disabled_before)
            logging.root.setLevel(level_before)
            logging.captureWarnings(False)
            if handler is not None:
                logging.root.removeHandler(handler)
            if env_before is None:
                os.environ.pop(PROGRESS_BARS_ENV, None)


def _options_error(exc: ValidationError) -> str:
    messages: list[str] = []
    for error in exc.errors():
        field = str(error["loc"][0]) if error["loc"] else ""
        flag = _FLAGS.get(field, field)
        if error["type"] == "greater_than":
            messages.append(f"{flag} harus lebih besar dari {error['ctx']['gt']}.")
        elif not field:  # model-level check: min_tokens < max_tokens
            messages.append("--min-tokens harus lebih kecil dari --max-tokens.")
        else:
            messages.append(f"Nilai {flag} tidak valid.")
    return "Opsi tidak valid: " + " ".join(messages)


def _is_pdf(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() == ".pdf"


def _jobs(source: Path, out: Path | None, recursive: bool) -> list[Job]:
    if source.is_file():
        return [Job(source, out or source.parent)]
    if not source.is_dir():
        raise InvalidInputError(f"File atau folder tidak ditemukan: {source}")
    candidates = source.rglob("*") if recursive else source.iterdir()
    pdfs = sorted((p for p in candidates if _is_pdf(p)), key=lambda p: p.relative_to(source))
    if not pdfs:
        where = "folder ini atau subfoldernya" if recursive else "folder ini"
        raise InvalidInputError(f"Tidak ada file PDF di {where}: {source}")
    return [Job(p, (out / p.parent.relative_to(source)) if out else p.parent) for p in pdfs]


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _save(result: ConvertResult, job: Job, opts: ConvertOptions, overwrite: bool) -> list[Path]:
    written: list[Path] = []
    for path in job.outputs(opts.chunks):
        if path.exists() and not overwrite:
            continue
        if path.name.endswith(CHUNKS_SUFFIX):
            _write(path, result.to_chunks_json() + "\n")
        else:
            _write(path, result.markdown)
        written.append(path)
    return written


def _error(message: str) -> None:
    typer.echo(message, err=True)


def _run(job: Job, opts: ConvertOptions, overwrite: bool, strict: bool, verbose: bool) -> Outcome:
    """Convert one PDF; raise ScribeError for unreadable input, return the outcome otherwise."""
    name = job.pdf.name
    if not overwrite and all(p.exists() for p in job.outputs(opts.chunks)):
        typer.echo(f"Dilewati: {name} (output sudah ada; pakai --overwrite untuk menimpa)")
        return Outcome.SKIPPED
    started = time.perf_counter()
    result = convert(job.pdf, opts)
    seconds = time.perf_counter() - started
    for warning in result.warnings:
        _error(f"Peringatan: {warning}")
    if strict and result.warnings:
        _error(f"Gagal: {name}: ada peringatan dan --strict aktif.")
        return Outcome.FAILED
    written = _save(result, job, opts, overwrite)
    targets = ", ".join(str(p) if verbose else p.name for p in written)
    timing = f" ({seconds:.1f} dtk)".replace(".", ",") if verbose else ""
    typer.echo(f"Berhasil: {name} -> {targets}{timing}")
    return Outcome.CONVERTED


def _internal_error(name: str, exc: Exception, verbose: bool) -> None:
    _error(f"Gagal: {name}: terjadi kesalahan internal ({type(exc).__name__}).")
    if verbose:
        _error("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
    else:
        _error("Jalankan ulang dengan --verbose untuk melihat detailnya.")


@app.command("convert")
def convert_command(
    source: Path = typer.Argument(..., metavar="INPUT", help="File .pdf atau folder."),
    out: Optional[Path] = typer.Option(  # noqa: UP045 - typer needs Optional on py3.10
        None, "--out", "-o", help="Folder output (default: sama dengan input)."
    ),
    chunks: bool = typer.Option(False, "--chunks", help="Tulis juga <nama>.chunks.json."),
    max_tokens: int = typer.Option(800, "--max-tokens", help="Batas token per chunk."),
    min_tokens: int = typer.Option(64, "--min-tokens", help="Chunk lebih kecil digabung."),
    exclude_references: bool = typer.Option(
        False, "--exclude-references", help="Jangan masukkan chunk Daftar Pustaka ke JSON."
    ),
    page_markers: bool = typer.Option(
        False, "--page-markers", help="Sisipkan <!-- page: N --> di Markdown."
    ),
    no_front_matter: bool = typer.Option(
        False, "--no-front-matter", help="Jangan tulis front matter YAML."
    ),
    recursive: bool = typer.Option(False, "--recursive", help="Untuk folder: termasuk subfolder."),
    overwrite: bool = typer.Option(
        False, "--overwrite", help="Timpa output yang sudah ada (default: lewati)."
    ),
    disable_rule: Optional[list[str]] = typer.Option(  # noqa: UP045
        None, "--disable-rule", help="Matikan aturan pascaproses (bisa diulang)."
    ),
    max_pages: int = typer.Option(300, "--max-pages", help="Batas jumlah halaman PDF."),
    strict: bool = typer.Option(False, "--strict", help="Peringatan dianggap gagal."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Tampilkan detail teknis."),
) -> None:
    """Konversi file PDF atau semua PDF di folder menjadi Markdown."""
    with _output_mode(verbose):
        _convert(
            source, out, chunks, max_tokens, min_tokens, exclude_references, page_markers,
            no_front_matter, recursive, overwrite, disable_rule, max_pages, strict, verbose,
        )  # fmt: skip


def _convert(
    source: Path,
    out: Path | None,
    chunks: bool,
    max_tokens: int,
    min_tokens: int,
    exclude_references: bool,
    page_markers: bool,
    no_front_matter: bool,
    recursive: bool,
    overwrite: bool,
    disable_rule: list[str] | None,
    max_pages: int,
    strict: bool,
    verbose: bool,
) -> None:
    try:
        opts = ConvertOptions(
            chunks=chunks,
            max_tokens=max_tokens,
            min_tokens=min_tokens,
            exclude_references=exclude_references,
            page_markers=page_markers,
            front_matter=not no_front_matter,
            disabled_rules=list(disable_rule or []),
            max_pages=max_pages,
        )
        validate_rule_ids(opts.disabled_rules)
        jobs = _jobs(source, out, recursive)
    except ValidationError as exc:
        _error(_options_error(exc))
        raise typer.Exit(EXIT_INVALID) from None
    except ScribeError as exc:
        _error(f"Gagal: {exc}")
        raise typer.Exit(EXIT_INVALID) from None

    if source.is_file():
        try:
            outcome = _run(jobs[0], opts, overwrite, strict, verbose)
        except ScribeError as exc:
            _error(f"Gagal: {exc}")
            raise typer.Exit(EXIT_INVALID) from None
        except Exception as exc:  # noqa: BLE001 - reported to the user, exit code 3
            _internal_error(source.name, exc, verbose)
            raise typer.Exit(EXIT_INTERNAL) from None
        raise typer.Exit(EXIT_PARTIAL if outcome is Outcome.FAILED else EXIT_OK)

    counts = {outcome: 0 for outcome in Outcome}
    for number, job in enumerate(jobs, 1):
        typer.echo(f"[{number}/{len(jobs)}] {job.pdf.relative_to(source)}")
        try:
            outcome = _run(job, opts, overwrite, strict, verbose)
        except ScribeError as exc:
            _error(f"Gagal: {job.pdf.name}: {exc}")
            outcome = Outcome.FAILED
        except Exception as exc:  # noqa: BLE001 - one bad file must not stop the batch
            _internal_error(job.pdf.name, exc, verbose)
            outcome = Outcome.FAILED
        counts[outcome] += 1
    typer.echo(
        f"Selesai: {counts[Outcome.CONVERTED]} berhasil, {counts[Outcome.SKIPPED]} dilewati, "
        f"{counts[Outcome.FAILED]} gagal."
    )
    raise typer.Exit(EXIT_PARTIAL if counts[Outcome.FAILED] else EXIT_OK)


@app.command()
def info() -> None:
    """Tampilkan versi, backend parser, dan lokasi model Docling."""
    typer.echo(f"caecilia-scribe {__version__}")
    typer.echo(f"Backend: {DEFAULT_BACKEND}")
    typer.echo(f"Docling: {docling_info.docling_version() or 'tidak terpasang'}")
    folder = docling_info.model_dir()
    if folder is None:
        typer.echo("Lokasi model Docling: tidak diketahui")
    else:
        note = "" if folder.exists() else " (belum ada)"
        typer.echo(f"Lokasi model Docling: {folder}{note}")

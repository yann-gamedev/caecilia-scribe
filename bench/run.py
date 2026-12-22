# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Run the benchmark systems on every manifest document (SPEC §10.6, D-027).

Local systems convert each PDF and write ``results/<system>/<id>.md``:

- ``scribe``: ``caecilia_scribe.convert()`` with default options;
- ``docling_raw``: Docling's own Markdown export without Scribe postprocessing (baseline).

External systems (``gemini``, ``chatgpt``, ``claude``) are never run: their files in
``results/<system>/`` are only counted, so the owner sees which ones are still missing.

Documents whose PDF is absent (real PDFs are not in git) are skipped with a note.

Usage::

    uv run python bench/run.py                                  # scribe and docling_raw
    uv run python bench/run.py --systems scribe --ids syn-001,syn-002
    uv run python bench/run.py --systems gemini,chatgpt,claude  # only check external files

Exit code: 0 all good, 1 a conversion failed, 2 bad arguments or manifest.
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from pathlib import Path

from benchlib import (
    BENCH_DIR,
    LOCAL_SYSTEMS,
    BenchError,
    Entry,
    load_manifest,
    parse_systems,
    pdf_path,
    result_path,
)

Runner = Callable[[Path], str]


def _run_scribe(pdf: Path) -> str:
    from caecilia_scribe import convert

    return convert(pdf).markdown


def _run_docling_raw(pdf: Path) -> str:
    from caecilia_scribe.parsers.docling_backend import export_raw_markdown

    return export_raw_markdown(pdf)


RUNNERS: dict[str, Runner] = {"scribe": _run_scribe, "docling_raw": _run_docling_raw}


def select_entries(entries: list[Entry], ids: str | None) -> list[Entry]:
    """The entries named in ``ids`` (comma-separated), in manifest order; all when ``None``."""
    if ids is None:
        return entries
    wanted = [part.strip() for part in ids.split(",") if part.strip()]
    known = {entry.id for entry in entries}
    unknown = [doc_id for doc_id in wanted if doc_id not in known]
    if unknown:
        raise BenchError(f"Id tidak ada di manifest: {', '.join(unknown)}")
    return [entry for entry in entries if entry.id in wanted]


def run_local(root: Path, system: str, entries: list[Entry], runner: Runner) -> int:
    """Convert every available PDF with ``runner``; return the number of failures."""
    failed = 0
    for entry in entries:
        pdf = pdf_path(root, entry)
        if not pdf.is_file():
            print(f"LEWATI {system} {entry.id}: PDF tidak ada ({pdf.as_posix()})")
            continue
        start = time.perf_counter()
        try:
            markdown = runner(pdf)
        except Exception as exc:  # one bad document must not stop the benchmark
            failed += 1
            print(f"GAGAL  {system} {entry.id}: {exc}", file=sys.stderr)
            continue
        target = result_path(root, system, entry.id)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(markdown.rstrip("\n") + "\n", encoding="utf-8", newline="\n")
        elapsed = time.perf_counter() - start
        print(f"OK     {system} {entry.id} ({elapsed:.1f} dtk)")
    return failed


def check_external(root: Path, system: str, entries: list[Entry]) -> None:
    """Report which documents already have a saved output of an external system."""
    missing = [e.id for e in entries if not result_path(root, system, e.id).is_file()]
    have = len(entries) - len(missing)
    print(f"{system}: {have} dari {len(entries)} dokumen punya hasil (tidak dijalankan).")
    if missing:
        print(f"  belum ada: {', '.join(missing)}")


def main(argv: list[str] | None = None, runners: dict[str, Runner] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Jalankan sistem benchmark.")
    parser.add_argument(
        "--systems",
        default=",".join(LOCAL_SYSTEMS),
        help="daftar sistem dipisah koma (bawaan: scribe,docling_raw)",
    )
    parser.add_argument("--ids", help="hanya dokumen ini, dipisah koma")
    parser.add_argument("--root", type=Path, default=BENCH_DIR, help="folder benchmark")
    args = parser.parse_args(argv)
    runners = RUNNERS if runners is None else runners

    try:
        systems = parse_systems(args.systems)
        entries = select_entries(load_manifest(args.root / "manifest.yaml"), args.ids)
    except BenchError as exc:
        print(f"Galat: {exc}", file=sys.stderr)
        return 2

    failed = 0
    for system in systems:
        if system in LOCAL_SYSTEMS:
            failed += run_local(args.root, system, entries, runners[system])
        else:
            check_external(args.root, system, entries)

    if failed:
        print(f"Selesai dengan {failed} kegagalan.", file=sys.stderr)
        return 1
    print("Selesai.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

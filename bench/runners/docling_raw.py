# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Benchmark baseline ``docling_raw``: Docling's own Markdown export, no Scribe postprocess.

SPEC §10.6. Writes ``bench/results/docling_raw/<id>.md`` for every input PDF.

Usage::

    uv run python bench/runners/docling_raw.py                  # all synthetic PDFs
    uv run python bench/runners/docling_raw.py path/to/a.pdf    # selected files or folders
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from caecilia_scribe.errors import ScribeError
from caecilia_scribe.parsers.docling_backend import export_raw_markdown

BENCH_DIR = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = BENCH_DIR / "datasets" / "synthetic" / "pdf"
DEFAULT_OUT = BENCH_DIR / "results" / "docling_raw"


def collect_pdfs(inputs: list[Path]) -> list[Path]:
    pdfs: list[Path] = []
    for item in inputs:
        if item.is_dir():
            pdfs.extend(sorted(p for p in item.iterdir() if p.suffix.lower() == ".pdf"))
        else:
            pdfs.append(item)
    return pdfs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Jalankan baseline docling_raw.")
    parser.add_argument("inputs", nargs="*", type=Path, help="file PDF atau folder")
    parser.add_argument("-o", "--out", type=Path, default=DEFAULT_OUT, help="folder output")
    args = parser.parse_args(argv)

    pdfs = collect_pdfs(args.inputs or [DEFAULT_INPUT])
    if not pdfs:
        print("Tidak ada PDF yang ditemukan.", file=sys.stderr)
        return 2
    args.out.mkdir(parents=True, exist_ok=True)

    failed = 0
    for pdf in pdfs:
        try:
            markdown = export_raw_markdown(pdf)
        except ScribeError as exc:
            failed += 1
            print(f"GAGAL  {pdf.name}: {exc}", file=sys.stderr)
            continue
        target = args.out / f"{pdf.stem}.md"
        target.write_text(markdown.rstrip("\n") + "\n", encoding="utf-8", newline="\n")
        print(f"OK     {pdf.name} -> {target.as_posix()}")

    print(f"Selesai: {len(pdfs) - failed} berhasil, {failed} gagal.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

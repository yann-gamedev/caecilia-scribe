# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Build synthetic benchmark PDFs from Markdown sources (SPEC §10.2).

For every ``bench/datasets/synthetic/src/<id>.md``:

1. read the ``template`` name from its YAML front matter;
2. convert Markdown -> Typst with Pandoc, using ``bench/templates/<template>.typ``;
3. compile Typst -> ``bench/datasets/synthetic/pdf/<id>.pdf``;
4. copy the Markdown source unchanged to ``bench/gt/<id>.md``.

Pandoc and Typst are external tools used only here, never by the package (see DECISIONS D-005).
The build is deterministic: embedded fonts only and a fixed creation timestamp.

Usage::

    uv run python bench/build_synthetic.py            # build everything
    uv run python bench/build_synthetic.py syn-001    # build selected ids
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

BENCH_DIR = Path(__file__).resolve().parent
SRC_DIR = BENCH_DIR / "datasets" / "synthetic" / "src"
PDF_DIR = BENCH_DIR / "datasets" / "synthetic" / "pdf"
GT_DIR = BENCH_DIR / "gt"
TEMPLATE_DIR = BENCH_DIR / "templates"
MANIFEST = BENCH_DIR / "manifest.yaml"

# Versions the committed PDFs were built with. Other versions may produce different bytes.
EXPECTED_VERSIONS = {"pandoc": "3.15", "typst": "0.15.1"}

# Markdown dialect: no smart punctuation, so the PDF text matches the source byte for byte.
PANDOC_FROM = "markdown-smart"
CREATION_TIMESTAMP = "0"


class BuildError(Exception):
    """A single document failed to build."""


def _first_lines(text: str, n: int = 15) -> str:
    lines = text.strip().splitlines()
    more = f"\n... ({len(lines) - n} baris lagi)" if len(lines) > n else ""
    return "\n".join(lines[:n]) + more


def find_tool(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise SystemExit(
            f"'{name}' tidak ditemukan di PATH. Pasang Pandoc dan Typst terlebih dahulu "
            "(lihat docs/DECISIONS.md, D-005)."
        )
    return path


def tool_version(exe: str) -> str:
    out = subprocess.run([exe, "--version"], capture_output=True, text=True, check=True).stdout
    # "pandoc 3.15" / "typst 0.15.1 (9dfd3a08)"
    return out.split()[1]


def read_front_matter(path: Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise BuildError(f"{path.name}: front matter YAML tidak ditemukan")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise BuildError(f"{path.name}: front matter YAML tidak ditutup")
    data = yaml.safe_load(text[4:end]) or {}
    if not isinstance(data, dict):
        raise BuildError(f"{path.name}: front matter harus berupa mapping")
    return data


def manifest_ids() -> set[str]:
    if not MANIFEST.exists():
        return set()
    entries = yaml.safe_load(MANIFEST.read_text(encoding="utf-8")) or []
    return {str(e["id"]) for e in entries if e.get("kind") == "synthetic"}


def build_one(src: Path, pandoc: str, typst: str) -> Path:
    doc_id = src.stem
    meta = read_front_matter(src)
    template_name = meta.get("template")
    if not isinstance(template_name, str):
        raise BuildError(f"{src.name}: field 'template' wajib ada di front matter")
    template = TEMPLATE_DIR / f"{template_name}.typ"
    if not template.exists():
        raise BuildError(f"{src.name}: template tidak dikenal: {template_name}")

    typ = subprocess.run(
        [pandoc, str(src), "-f", PANDOC_FROM, "-t", "typst", "--wrap=preserve",
         "--template", str(template)],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )  # fmt: skip
    if typ.returncode != 0:
        raise BuildError(f"{src.name}: pandoc gagal:\n{_first_lines(typ.stderr)}")

    PDF_DIR.mkdir(parents=True, exist_ok=True)
    out = PDF_DIR / f"{doc_id}.pdf"
    tmp = out.with_suffix(".pdf.tmp")
    # Typst reads the document from stdin; relative image paths resolve against --root.
    compiled = subprocess.run(
        [typst, "compile", "--ignore-system-fonts", "--creation-timestamp", CREATION_TIMESTAMP,
         "--root", str(SRC_DIR), "--format", "pdf", "-", str(tmp)],
        input=typ.stdout.encode("utf-8"), capture_output=True, check=False,
    )  # fmt: skip
    if compiled.returncode != 0:
        tmp.unlink(missing_ok=True)
        stderr = compiled.stderr.decode("utf-8", "replace")
        raise BuildError(f"{src.name}: typst gagal:\n{_first_lines(stderr)}")
    tmp.replace(out)

    GT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, GT_DIR / f"{doc_id}.md")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bangun PDF sintetis dari sumber Markdown.")
    parser.add_argument("ids", nargs="*", help="id dokumen (default: semua)")
    args = parser.parse_args(argv)

    pandoc, typst = find_tool("pandoc"), find_tool("typst")
    for name, exe in (("pandoc", pandoc), ("typst", typst)):
        found = tool_version(exe)
        if found != EXPECTED_VERSIONS[name]:
            print(
                f"Peringatan: {name} {found} terpasang, PDF di repo dibangun dengan "
                f"{EXPECTED_VERSIONS[name]}. Hasil bisa berbeda byte.",
                file=sys.stderr,
            )

    sources = sorted(SRC_DIR.glob("*.md"))
    if args.ids:
        wanted = set(args.ids)
        sources = [s for s in sources if s.stem in wanted]
        missing = wanted - {s.stem for s in sources}
        if missing:
            print(f"Sumber tidak ditemukan: {', '.join(sorted(missing))}", file=sys.stderr)
            return 2
    if not sources:
        print(f"Tidak ada sumber Markdown di {SRC_DIR}", file=sys.stderr)
        return 2

    listed = manifest_ids()
    failed = 0
    for src in sources:
        try:
            out = build_one(src, pandoc, typst)
        except BuildError as exc:
            failed += 1
            print(f"GAGAL  {src.stem}: {exc}", file=sys.stderr)
            continue
        note = "" if src.stem in listed else "  (belum ada di manifest.yaml)"
        print(f"OK     {src.stem} -> {out.relative_to(BENCH_DIR.parent).as_posix()}{note}")

    print(f"Selesai: {len(sources) - failed} berhasil, {failed} gagal.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

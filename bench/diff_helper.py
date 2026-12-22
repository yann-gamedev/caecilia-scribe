# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Show where the AI outputs of one document disagree, to guide manual GT correction.

SPEC §10.3 step 3, task 8.7, details in DECISIONS D-029. For each document, the outputs of
the AI systems (``results/<system>/<id>.md``) are cut into units: one per heading, paragraph,
code block and table row. The first system that has a file is the reference. Every other
system's units are aligned to the reference units in order (an alignment that maximizes the
total ``fuzz.ratio`` of pairs scoring at least ``PAIR_MIN``).

The resulting Markdown lists only the disagreements:

- a reference unit that some system writes differently or leaves out, shown in full for the
  reference and as a word diff (``[-removed-]{+added+}``) for the others;
- a unit that only a non-reference system has, with the place it would go.

Units that every system writes identically are left out: they need no manual check.
Nothing is run and nothing under ``gt/`` is written. The default output folder
``results/_diff/`` is ignored by git, like all results.

Usage::

    uv run python bench/diff_helper.py                    # every real document
    uv run python bench/diff_helper.py real-001 real-002
    uv run python bench/diff_helper.py real-001 --systems gemini,claude
"""

from __future__ import annotations

import argparse
import difflib
import sys
from dataclasses import dataclass
from pathlib import Path

from benchlib import (
    BENCH_DIR,
    EXTERNAL_SYSTEMS,
    BenchError,
    load_manifest,
    parse_systems,
    read_markdown,
    result_path,
)
from mdparse import parse_blocks
from rapidfuzz import fuzz

PAIR_MIN = 60.0
"""Minimum ``fuzz.ratio`` (0..100) for two units to be treated as versions of the same part."""

KIND_LABELS = {"heading": "judul", "paragraph": "paragraf", "table": "baris tabel", "code": "kode"}


@dataclass(frozen=True)
class Unit:
    """One comparable piece of an output."""

    kind: str
    text: str


def units(markdown: str) -> list[Unit]:
    """Headings (with ``#`` marks), paragraphs, code blocks and table rows, in order."""
    result: list[Unit] = []
    for block in parse_blocks(markdown):
        if block.kind == "heading":
            result.append(Unit("heading", f"{'#' * block.level} {block.text}"))
        elif block.kind == "table":
            result.extend(Unit("table", "| " + " | ".join(row) + " |") for row in block.rows)
        else:
            result.append(Unit(block.kind, block.text))
    return result


def align(reference: list[Unit], other: list[Unit]) -> dict[int, int]:
    """Order-keeping pairs ``reference index -> other index`` with the highest total score."""
    n, m = len(reference), len(other)
    score = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            best = max(score[i - 1][j], score[i][j - 1])
            pair = fuzz.ratio(reference[i - 1].text, other[j - 1].text, score_cutoff=PAIR_MIN)
            if pair:
                best = max(best, score[i - 1][j - 1] + pair)
            score[i][j] = best
    pairs: dict[int, int] = {}
    i, j = n, m
    while i > 0 and j > 0:
        pair = fuzz.ratio(reference[i - 1].text, other[j - 1].text, score_cutoff=PAIR_MIN)
        if pair and score[i][j] == score[i - 1][j - 1] + pair:
            pairs[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif score[i][j] == score[i - 1][j]:
            i -= 1
        else:
            j -= 1
    return pairs


def word_diff(old: str, new: str) -> str:
    """``new`` written against ``old``: removed words as ``[-…-]``, added words as ``{+…+}``."""
    a, b = old.split(), new.split()
    parts: list[str] = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            parts.append(" ".join(a[i1:i2]))
            continue
        if i2 > i1:
            parts.append("[-" + " ".join(a[i1:i2]) + "-]")
        if j2 > j1:
            parts.append("{+" + " ".join(b[j1:j2]) + "+}")
    return " ".join(parts)


def _place(index: int, reference: list[Unit]) -> str:
    """Where reference unit ``index`` sits: its number and the nearest heading above it."""
    heading = next(
        (reference[k].text for k in range(index - 1, -1, -1) if reference[k].kind == "heading"),
        None,
    )
    label = f"bagian {index + 1}"
    return f"{label}, di bawah «{heading.lstrip('#').strip()}»" if heading else label


def compare(doc_id: str, outputs: dict[str, str]) -> str:
    """The disagreement report of one document; ``outputs`` maps system -> Markdown, in order."""
    systems = list(outputs)
    ref_name = systems[0]
    reference = units(outputs[ref_name])
    others = {name: units(outputs[name]) for name in systems[1:]}
    pairs = {name: align(reference, found) for name, found in others.items()}

    sections: list[list[str]] = []
    differing = 0
    for i, unit in enumerate(reference):
        versions = {name: pairs[name].get(i) for name in others}
        if all(j is not None and others[n][j].text == unit.text for n, j in versions.items()):
            continue
        differing += 1
        lines = [
            f"### {KIND_LABELS[unit.kind].capitalize()} — {_place(i, reference)}",
            "",
            f"- **{ref_name}** (acuan): {unit.text}",
        ]
        for name, j in versions.items():
            if j is None:
                lines.append(f"- **{name}**: _(tidak ada)_")
            elif others[name][j].text == unit.text:
                lines.append(f"- **{name}**: _(sama dengan acuan)_")
            else:
                lines.append(f"- **{name}**: {word_diff(unit.text, others[name][j].text)}")
        sections.append(lines)

    extras = 0
    for name, found in others.items():
        paired = sorted(pairs[name].items(), key=lambda item: item[1])
        for j, unit in enumerate(found):
            if j in pairs[name].values():
                continue
            extras += 1
            before = [i for i, jj in paired if jj < j]
            where = f"setelah {_place(before[-1], reference)}" if before else "di awal dokumen"
            sections.append(
                [
                    f"### Hanya di {name} — {where}",
                    "",
                    f"- **{name}** ({KIND_LABELS[unit.kind]}): {unit.text}",
                ]
            )

    header = [
        f"# Perbedaan output AI: {doc_id}",
        "",
        "Dibuat oleh `bench/diff_helper.py`. Bagian yang ditulis sama oleh semua sistem tidak",
        "ditampilkan. Cocokkan setiap bagian di bawah ke PDF asli sebelum menulis GT.",
        "Penanda: `[-…-]` ada di acuan tetapi tidak di sistem itu, `{+…+}` sebaliknya.",
        "",
        f"- Sistem: {', '.join(systems)} (acuan: {ref_name})",
        f"- Bagian acuan: {len(reference)}, berbeda: {differing}, hanya di sistem lain: {extras}",
    ]
    if not sections:
        header += ["", "Semua sistem menulis isi yang sama."]
    body = [line for section in sections for line in ["", *section]]
    return "\n".join(header + body) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tampilkan perbedaan output AI per dokumen.")
    parser.add_argument("ids", nargs="*", help="id dokumen (bawaan: semua dokumen nyata)")
    parser.add_argument(
        "--systems",
        default=",".join(EXTERNAL_SYSTEMS),
        help="sistem yang dibandingkan, urutan pertama jadi acuan (bawaan: gemini,chatgpt,claude)",
    )
    parser.add_argument("--root", type=Path, default=BENCH_DIR, help="folder benchmark")
    parser.add_argument("--out-dir", type=Path, help="folder hasil (bawaan: <root>/results/_diff)")
    args = parser.parse_args(argv)

    try:
        systems = parse_systems(args.systems)
        entries = load_manifest(args.root / "manifest.yaml")
    except BenchError as exc:
        print(f"Galat: {exc}", file=sys.stderr)
        return 2
    known = {e.id for e in entries}
    unknown = [doc_id for doc_id in args.ids if doc_id not in known]
    if unknown:
        print(f"Galat: id tidak ada di manifest: {', '.join(unknown)}", file=sys.stderr)
        return 2
    ids = args.ids or [e.id for e in entries if e.kind == "real"]
    if not ids:
        print("Galat: manifest belum punya dokumen nyata.", file=sys.stderr)
        return 2

    out_dir = args.out_dir or args.root / "results" / "_diff"
    for doc_id in ids:
        outputs = {
            name: read_markdown(path)
            for name in systems
            if (path := result_path(args.root, name, doc_id)).is_file()
        }
        if len(outputs) < 2:
            print(f"LEWATI {doc_id}: perlu hasil minimal dua sistem (ada {len(outputs)}).")
            continue
        report = compare(doc_id, outputs)
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out_dir / f"{doc_id}.md"
        target.write_text(report, encoding="utf-8", newline="\n")
        print(f"OK     {doc_id} -> {target.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

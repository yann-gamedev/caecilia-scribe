# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Score every saved result against its ground truth and write ``bench/REPORT.md``.

SPEC §10.6, details in DECISIONS D-028. The report has:

1. a system x metric table of means over all documents;
2. means per manifest feature (and per kind: synthetic, real), one table per metric;
3. per system, the 5 documents with the lowest ``text_sim``;
4. every score of every document, per system.

Nothing is run: only ``results/<system>/<id>.md`` and ``gt/<id>.md`` are read. The report
holds no timestamp, so the same inputs give the same bytes. A GT whose front matter says
``status: draft`` is scored like any other, but listed in the header as not yet checked by
the owner (D-034).

Usage::

    uv run python bench/report.py                      # every system with a results folder
    uv run python bench/report.py --systems scribe,docling_raw --out out/REPORT.md
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from benchlib import (
    ALL_SYSTEMS,
    BENCH_DIR,
    BenchError,
    Entry,
    gt_path,
    load_manifest,
    parse_systems,
    read_markdown,
    result_path,
)
from mdparse import split_front_matter
from metrics import LOWER_IS_BETTER, METRICS, score_all

WORST_COUNT = 5
WORST_KEY = "text_sim"
KIND_LABELS = {"synthetic": "sintetis", "real": "nyata"}


@dataclass(frozen=True)
class Score:
    """The metric values of one system on one document."""

    system: str
    entry: Entry
    values: dict[str, float | None]


def available_systems(root: Path) -> list[str]:
    """Known systems that have a results folder, in the fixed order of ``ALL_SYSTEMS``."""
    return [s for s in ALL_SYSTEMS if (root / "results" / s).is_dir()]


def collect_scores(
    root: Path, entries: list[Entry], systems: list[str]
) -> tuple[list[Score], list[Entry]]:
    """Scores of every (system, document) with both a result and a GT; plus entries without GT."""
    scores: list[Score] = []
    without_gt: list[Entry] = []
    for entry in entries:
        gt_file = gt_path(root, entry.id)
        if not gt_file.is_file():
            without_gt.append(entry)
            continue
        gt = read_markdown(gt_file)
        for system in systems:
            result = result_path(root, system, entry.id)
            if result.is_file():
                scores.append(Score(system, entry, score_all(read_markdown(result), gt)))
    return scores, without_gt


def draft_ids(root: Path, entries: list[Entry]) -> list[str]:
    """Ids, in manifest order, whose GT front matter says ``status: draft`` (D-034)."""
    drafts = []
    for entry in entries:
        gt_file = gt_path(root, entry.id)
        if gt_file.is_file():
            front_matter, _ = split_front_matter(read_markdown(gt_file))
            if front_matter.get("status") == "draft":
                drafts.append(entry.id)
    return drafts


def mean(values: list[float | None]) -> float | None:
    """Mean of the values that are not ``None``; ``None`` when there are none."""
    present = [v for v in values if v is not None]
    return sum(present) / len(present) if present else None


def fmt(value: float | None) -> str:
    return "—" if value is None else f"{value:.3f}"


def metric_label(name: str) -> str:
    return f"{name} {'↓' if name in LOWER_IS_BETTER else '↑'}"


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return lines


def _by_system(scores: list[Score], system: str) -> list[Score]:
    return [s for s in scores if s.system == system]


def _system_section(scores: list[Score], systems: list[str], entries: list[Entry]) -> list[str]:
    rows = []
    for system in systems:
        mine = _by_system(scores, system)
        means = [fmt(mean([s.values[m] for s in mine])) for m in METRICS]
        rows.append([system, str(len(mine)), *means])
    lines = [
        "## Skor per sistem",
        "",
        "Rata-rata atas dokumen yang punya hasil sistem itu (kolom *Dokumen*).",
        "",
        *_table(["Sistem", "Dokumen", *map(metric_label, METRICS)], rows),
    ]
    scored_ids = {s.entry.id for s in scores}
    notes = []
    for system in systems:
        have = {s.entry.id for s in _by_system(scores, system)}
        missing = [e.id for e in entries if e.id in scored_ids and e.id not in have]
        if missing:
            notes.append(f"- {system}: belum ada hasil untuk {', '.join(missing)}")
    if notes:
        lines += ["", *notes]
    return lines


def _groups(scores: list[Score]) -> list[tuple[str, set[str]]]:
    """(label, document ids) per kind, then per feature in alphabetical order."""
    entries = {s.entry.id: s.entry for s in scores}
    groups: list[tuple[str, set[str]]] = []
    for kind, label in KIND_LABELS.items():
        ids = {i for i, e in entries.items() if e.kind == kind}
        if ids:
            groups.append((f"*{label}*", ids))
    features = sorted({f for e in entries.values() for f in e.features})
    for feature in features:
        groups.append((feature, {i for i, e in entries.items() if feature in e.features}))
    return groups


def _feature_section(scores: list[Score], systems: list[str]) -> list[str]:
    lines = [
        "## Rata-rata per fitur",
        "",
        "Fitur diambil dari `manifest.yaml`. Baris bercetak miring mengelompokkan menurut jenis.",
    ]
    groups = _groups(scores)
    for metric in METRICS:
        rows = []
        for label, ids in groups:
            cells = [
                fmt(mean([s.values[metric] for s in _by_system(scores, sys_) if s.entry.id in ids]))
                for sys_ in systems
            ]
            rows.append([label, str(len(ids)), *cells])
        lines += [
            "",
            f"### {metric_label(metric)}",
            "",
            *_table(["Fitur", "Dokumen", *systems], rows),
        ]
    return lines


def _score_rows(scores: list[Score]) -> list[list[str]]:
    return [[s.entry.id, *(fmt(s.values[m]) for m in METRICS)] for s in scores]


def _worst_section(scores: list[Score], systems: list[str]) -> list[str]:
    lines = [
        f"## {WORST_COUNT} dokumen terburuk",
        "",
        f"Per sistem, diurutkan dari `{WORST_KEY}` terendah.",
    ]
    for system in systems:
        mine = _by_system(scores, system)
        if not mine:
            continue
        worst = sorted(mine, key=lambda s: (s.values[WORST_KEY], s.entry.id))[:WORST_COUNT]
        header = ["Dokumen", *map(metric_label, METRICS)]
        lines += ["", f"### {system}", "", *_table(header, _score_rows(worst))]
    return lines


def _all_section(scores: list[Score], systems: list[str]) -> list[str]:
    lines = ["## Skor per dokumen"]
    for system in systems:
        mine = _by_system(scores, system)
        if not mine:
            continue
        header = ["Dokumen", *map(metric_label, METRICS)]
        lines += ["", f"### {system}", "", *_table(header, _score_rows(mine))]
    return lines


def build_report(
    entries: list[Entry],
    systems: list[str],
    scores: list[Score],
    without_gt: list[Entry],
    drafts: list[str] | None = None,
) -> str:
    """The Markdown of ``REPORT.md``."""
    scored = {s.entry.id: s.entry for s in scores}
    by_kind = {kind: sum(e.kind == kind for e in scored.values()) for kind in KIND_LABELS}
    skipped = ", ".join(e.id for e in without_gt) or "—"
    lines = [
        "# Laporan Benchmark Caecilia Scribe",
        "",
        "Dibuat oleh `uv run python bench/report.py` dari `bench/results/` dan `bench/gt/`.",
        "Metrik: SPEC §10.5, detail perhitungan di `docs/DECISIONS.md` D-026.",
        "↑ makin besar makin baik, ↓ makin kecil makin baik, — tidak berlaku atau tidak ada data.",
        "",
        f"- Dokumen dinilai: {len(scored)} "
        f"(sintetis {by_kind['synthetic']}, nyata {by_kind['real']})",
        f"- Dokumen tanpa ground truth (dilewati): {skipped}",
        f"- Sistem: {', '.join(systems)}",
        *([f"- Ground truth draf, belum diperiksa pemilik: {', '.join(drafts)}"] if drafts else []),
        "",
        *_system_section(scores, systems, entries),
        "",
        *_feature_section(scores, systems),
        "",
        *_worst_section(scores, systems),
        "",
        *_all_section(scores, systems),
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Buat laporan benchmark.")
    parser.add_argument("--systems", help="daftar sistem dipisah koma (bawaan: yang punya hasil)")
    parser.add_argument("--root", type=Path, default=BENCH_DIR, help="folder benchmark")
    parser.add_argument("--out", type=Path, help="file laporan (bawaan: <root>/REPORT.md)")
    args = parser.parse_args(argv)

    try:
        entries = load_manifest(args.root / "manifest.yaml")
        systems = parse_systems(args.systems) if args.systems else available_systems(args.root)
    except BenchError as exc:
        print(f"Galat: {exc}", file=sys.stderr)
        return 2

    scores, without_gt = collect_scores(args.root, entries, systems)
    if not scores:
        print("Galat: belum ada hasil untuk dinilai. Jalankan bench/run.py dulu.", file=sys.stderr)
        return 2

    out = args.out or args.root / "REPORT.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    report = build_report(entries, systems, scores, without_gt, draft_ids(args.root, entries))
    out.write_text(report, encoding="utf-8", newline="\n")
    print(f"Laporan ditulis: {out.as_posix()} ({len(scores)} skor)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Benchmark metrics (SPEC §10.5, details in DECISIONS D-026).

Every metric takes the system's Markdown output and the ground truth (GT) Markdown, both as
strings. The GT may start with a YAML front matter block; ``noise_rate`` reads it.

A metric returns ``None`` when it does not apply to the document (for example
``table_cell_acc`` on a GT without tables). Reports show ``None`` as "—" and leave it out of
averages.

| Metric           | Range   | Better |
|------------------|---------|--------|
| ``text_sim``       | 0..1    | higher |
| ``heading_f1``     | 0..1    | higher |
| ``table_cell_acc`` | 0..1    | higher |
| ``noise_rate``     | 0..1    | lower  |
| ``order_score``    | -1..1   | higher |
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable
from typing import Any

from mdparse import Block, line_plain, normalize, parse_blocks, plain_text, split_front_matter
from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein

METRICS: tuple[str, ...] = (
    "text_sim",
    "heading_f1",
    "table_cell_acc",
    "noise_rate",
    "order_score",
)
LOWER_IS_BETTER: frozenset[str] = frozenset({"noise_rate"})

TABLE_PAIR_MIN = 50.0
"""Minimum ``fuzz.ratio`` (0..100) between flattened tables for a GT table to be paired."""

PARAGRAPH_PAIR_MIN = 80.0
"""Minimum ``fuzz.ratio`` (0..100) for a paragraph pair (SPEC §10.5: fuzzy match >= 0.8)."""

HEADER_MATCH_MIN = 90.0
"""Minimum ``fuzz.ratio`` (0..100) for an output line to count as the GT running header."""

FOOTER_BY_TEMPLATE: dict[str, str] = {
    "single-column": r"\d+",
    "two-column-journal": r"Halaman \d+",
    "long-table": r"- ?\d+ ?-",
}
"""Page footer of each synthetic template (``bench/templates/``), as a regular expression."""


def text_sim(output: str, gt: str) -> float:
    """1 - normalized Levenshtein distance between the plain texts of output and GT."""
    return float(Levenshtein.normalized_similarity(plain_text(output), plain_text(gt)))


def _heading_key(block: Block) -> tuple[int, str]:
    return block.level, block.text.casefold()


def heading_f1(output: str, gt: str) -> float:
    """F1 over the multiset of ``(level, normalized text)`` headings.

    Heading texts are compared without inline Markdown, case-insensitively, with whitespace
    collapsed. Two documents without headings score 1.0.
    """
    found = Counter(_heading_key(b) for b in parse_blocks(output) if b.kind == "heading")
    wanted = Counter(_heading_key(b) for b in parse_blocks(gt) if b.kind == "heading")
    if not found and not wanted:
        return 1.0
    hits = sum((found & wanted).values())
    if hits == 0:
        return 0.0
    precision = hits / sum(found.values())
    recall = hits / sum(wanted.values())
    return 2 * precision * recall / (precision + recall)


def _row_hits(found: tuple[str, ...], wanted: tuple[str, ...]) -> int:
    return sum(1 for a, b in zip(found, wanted) if a == b)


def _cell_accuracy(
    found: tuple[tuple[str, ...], ...], wanted: tuple[tuple[str, ...], ...]
) -> float:
    """Share of GT cells matched, with rows aligned in order to match the most cells.

    Within a row, cells are compared by column. Rows are aligned like a sequence alignment
    (each row used at most once, no crossing, gaps free), so one extra or missing row costs
    only its own cells.
    """
    total = sum(len(row) for row in wanted)
    if total == 0:
        return 1.0
    # best[i][j]: most matching cells using the first i GT rows and first j output rows
    best = [[0] * (len(found) + 1) for _ in range(len(wanted) + 1)]
    for i, gt_row in enumerate(wanted, start=1):
        for j, out_row in enumerate(found, start=1):
            best[i][j] = max(
                best[i - 1][j],
                best[i][j - 1],
                best[i - 1][j - 1] + _row_hits(out_row, gt_row),
            )
    return best[-1][-1] / total


def table_cell_acc(output: str, gt: str) -> float | None:
    """Mean, over GT tables paired with an output table, of the share of matching cells.

    Tables are paired one to one, greedily by the highest ``fuzz.ratio`` between their
    flattened texts (at least ``TABLE_PAIR_MIN``). Cells are compared as plain text, by
    column, after aligning rows in order (see ``_cell_accuracy``). ``None`` when the GT has
    no table; 0.0 when no GT table could be paired.
    """
    wanted = [b for b in parse_blocks(gt) if b.kind == "table"]
    if not wanted:
        return None
    found = [b for b in parse_blocks(output) if b.kind == "table"]
    candidates = sorted(
        (-fuzz.ratio(w.text, f.text), wi, fi)
        for wi, w in enumerate(wanted)
        for fi, f in enumerate(found)
    )
    used_w: set[int] = set()
    used_f: set[int] = set()
    scores: list[float] = []
    for neg_score, wi, fi in candidates:
        if -neg_score < TABLE_PAIR_MIN or wi in used_w or fi in used_f:
            continue
        used_w.add(wi)
        used_f.add(fi)
        scores.append(_cell_accuracy(found[fi].rows, wanted[wi].rows))
    return sum(scores) / len(scores) if scores else 0.0


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(v) for v in value]
    return [str(value)]


def noise_patterns(front_matter: dict[str, Any]) -> tuple[list[str], list[re.Pattern[str]]]:
    """Running headers (texts) and page footers (regexes) a correct output must not contain.

    Read from the GT front matter: ``journal`` and ``header`` (text or list of texts) are
    headers; ``footer`` (regex or list of regexes) and the footer of ``template``
    (``FOOTER_BY_TEMPLATE``) are footers.
    """
    headers = [
        normalize(h).casefold()
        for h in _as_list(front_matter.get("journal")) + _as_list(front_matter.get("header"))
        if normalize(h)
    ]
    footers = _as_list(front_matter.get("footer"))
    template = front_matter.get("template")
    if template in FOOTER_BY_TEMPLATE:
        footers.append(FOOTER_BY_TEMPLATE[str(template)])
    return headers, [re.compile(f, re.IGNORECASE) for f in footers]


def _output_lines(markdown: str) -> list[str]:
    """Non-empty plain-text lines outside code blocks and tables."""
    _, body = split_front_matter(markdown)
    lines: list[str] = []
    in_code: str | None = None
    for raw in body.split("\n"):
        stripped = raw.strip()
        if in_code is not None:
            if stripped.startswith(in_code):
                in_code = None
            continue
        if stripped.startswith(("```", "~~~")):
            in_code = stripped[:3]
            continue
        if stripped.startswith("|") or (stripped.startswith("+") and stripped.endswith("+")):
            continue
        text = line_plain(raw)
        if text:
            lines.append(text)
    return lines


def _is_noise(line: str, headers: list[str], footers: list[re.Pattern[str]]) -> bool:
    folded = line.casefold()
    for header in headers:
        if folded.startswith(header) or folded.endswith(header):
            return True
        if fuzz.ratio(folded, header) >= HEADER_MATCH_MIN:
            return True
    return any(footer.fullmatch(line) for footer in footers)


def noise_rate(output: str, gt: str) -> float | None:
    """Share of output lines that are a GT running header or page footer.

    A line is a header when it equals, starts with, ends with, or is at least
    ``HEADER_MATCH_MIN`` similar to a header text (case-insensitive). A line is a footer when a
    footer regex matches all of it. ``None`` when the GT front matter names no header or footer.
    """
    headers, footers = noise_patterns(split_front_matter(gt)[0])
    if not headers and not footers:
        return None
    lines = _output_lines(output)
    if not lines:
        return 0.0
    return sum(_is_noise(line, headers, footers) for line in lines) / len(lines)


def _paragraphs(markdown: str) -> list[str]:
    return [b.text for b in parse_blocks(markdown) if b.kind == "paragraph"]


def kendall_tau(ranks: list[int]) -> float:
    """Kendall tau-a of a sequence against its sorted order (no ties expected)."""
    n = len(ranks)
    concordant = discordant = 0
    for i in range(n):
        for j in range(i + 1, n):
            if ranks[i] < ranks[j]:
                concordant += 1
            elif ranks[i] > ranks[j]:
                discordant += 1
    pairs = n * (n - 1) / 2
    return (concordant - discordant) / pairs


def order_score(output: str, gt: str) -> float | None:
    """Kendall tau between GT and output order of paired paragraphs.

    Each GT paragraph, in order, is paired with the not yet paired output paragraph of highest
    ``fuzz.ratio`` (at least ``PARAGRAPH_PAIR_MIN``; ties go to the earlier one). ``None`` when
    fewer than two paragraphs could be paired.
    """
    found = _paragraphs(output)
    used: set[int] = set()
    ranks: list[int] = []
    for paragraph in _paragraphs(gt):
        best, best_score = -1, PARAGRAPH_PAIR_MIN
        for i, candidate in enumerate(found):
            if i in used:
                continue
            score = fuzz.ratio(paragraph, candidate, score_cutoff=best_score)
            if score > best_score or (best < 0 and score >= best_score):
                best, best_score = i, score
        if best >= 0:
            used.add(best)
            ranks.append(best)
    if len(ranks) < 2:
        return None
    return kendall_tau(ranks)


METRIC_FUNCTIONS: dict[str, Callable[[str, str], float | None]] = {
    "text_sim": text_sim,
    "heading_f1": heading_f1,
    "table_cell_acc": table_cell_acc,
    "noise_rate": noise_rate,
    "order_score": order_score,
}


def score_all(output: str, gt: str) -> dict[str, float | None]:
    """Every metric of ``METRICS`` for one output against its GT."""
    return {name: METRIC_FUNCTIONS[name](output, gt) for name in METRICS}

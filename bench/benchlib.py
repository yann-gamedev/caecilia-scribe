# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Shared pieces of the benchmark scripts: manifest, file layout, systems (SPEC §10, D-027).

Layout under the benchmark folder (``bench/`` by default)::

    manifest.yaml                       documents and their features (SPEC §10.1)
    datasets/synthetic/pdf/<id>.pdf     synthetic PDFs (kind: synthetic)
    datasets/real/<id>.pdf              real journal PDFs (kind: real, never committed)
    gt/<id>.md                          ground truth
    results/<system>/<id>.md            output of each system

Local systems (``LOCAL_SYSTEMS``) are run by ``run.py``. External systems
(``EXTERNAL_SYSTEMS``) are AI assistants whose outputs the owner saves by hand; the scripts
only read them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

BENCH_DIR = Path(__file__).resolve().parent

LOCAL_SYSTEMS: tuple[str, ...] = ("scribe", "docling_raw")
EXTERNAL_SYSTEMS: tuple[str, ...] = ("gemini", "chatgpt", "claude")
ALL_SYSTEMS: tuple[str, ...] = LOCAL_SYSTEMS + EXTERNAL_SYSTEMS

KINDS: tuple[str, ...] = ("synthetic", "real")

_WRAPPER_OPEN = re.compile(r"^(`{3,}|~{3,})[ \t]*(?:markdown|md)?[ \t]*$", re.IGNORECASE)


class BenchError(Exception):
    """A benchmark input is missing or malformed; the message is for the user (Indonesian)."""


@dataclass(frozen=True)
class Entry:
    """One document of the manifest."""

    id: str
    kind: str
    features: tuple[str, ...] = ()
    license: str | None = None
    source_url: str | None = None


def load_manifest(path: Path) -> list[Entry]:
    """Read and check ``manifest.yaml``: a list of entries with a unique ``id`` and a ``kind``."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise BenchError(f"Manifest tidak ditemukan: {path.as_posix()}") from exc
    except yaml.YAMLError as exc:
        raise BenchError(f"Manifest bukan YAML yang valid: {path.as_posix()}") from exc
    if not isinstance(data, list):
        raise BenchError("Manifest harus berupa daftar dokumen.")

    entries: list[Entry] = []
    seen: set[str] = set()
    for number, item in enumerate(data, start=1):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            raise BenchError(f"Entri manifest ke-{number} tidak punya `id`.")
        doc_id = item["id"]
        if doc_id in seen:
            raise BenchError(f"Id ganda di manifest: {doc_id}")
        seen.add(doc_id)
        kind = item.get("kind")
        if kind not in KINDS:
            raise BenchError(f"`kind` {doc_id} harus salah satu dari: {', '.join(KINDS)}.")
        features = item.get("features") or []
        if not isinstance(features, list):
            raise BenchError(f"`features` {doc_id} harus berupa daftar.")
        entries.append(
            Entry(
                id=doc_id,
                kind=kind,
                features=tuple(str(f) for f in features),
                license=_optional_str(item.get("license")),
                source_url=_optional_str(item.get("source_url")),
            )
        )
    return entries


def _optional_str(value: object) -> str | None:
    return None if value is None else str(value)


def pdf_path(root: Path, entry: Entry) -> Path:
    """Where the PDF of ``entry`` lives."""
    folder = "synthetic/pdf" if entry.kind == "synthetic" else "real"
    return root / "datasets" / folder / f"{entry.id}.pdf"


def gt_path(root: Path, doc_id: str) -> Path:
    """Where the ground truth of ``doc_id`` lives."""
    return root / "gt" / f"{doc_id}.md"


def result_path(root: Path, system: str, doc_id: str) -> Path:
    """Where the output of ``system`` for ``doc_id`` lives."""
    return root / "results" / system / f"{doc_id}.md"


def parse_systems(value: str) -> list[str]:
    """``"scribe,docling_raw"`` -> ``["scribe", "docling_raw"]``; unknown names are an error."""
    systems: list[str] = []
    for name in (part.strip() for part in value.split(",")):
        if not name:
            continue
        if name not in ALL_SYSTEMS:
            raise BenchError(f"Sistem tidak dikenal: {name}. Pilihan: {', '.join(ALL_SYSTEMS)}.")
        if name not in systems:
            systems.append(name)
    if not systems:
        raise BenchError("Sebutkan minimal satu sistem.")
    return systems


def read_markdown(path: Path) -> str:
    """Read a Markdown result or GT file written by any tool.

    Accepts a UTF-8 byte order mark and Windows line endings. When the whole file is one
    fenced block labelled ``markdown``/``md`` (or unlabelled), as chat assistants often answer,
    the fence is removed and its content returned.
    """
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    return unwrap_fence(text)


def unwrap_fence(text: str) -> str:
    """The content of ``text`` if all of it is one Markdown-labelled fence (``read_markdown``)."""
    lines = text.strip("\n").split("\n")
    if len(lines) < 2:
        return text
    opening = _WRAPPER_OPEN.match(lines[0].strip())
    if not opening or lines[-1].strip() != opening.group(1):
        return text
    return "\n".join(lines[1:-1]) + "\n"

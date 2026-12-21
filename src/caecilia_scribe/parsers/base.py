# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Parser backend interface (SPEC §5.1) and a minimal backend registry."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Protocol, runtime_checkable

from caecilia_scribe.errors import InvalidInputError
from caecilia_scribe.models import ConvertOptions, Document


@runtime_checkable
class ParserBackend(Protocol):
    """Turns a PDF into an IR `Document` with blocks in reading order."""

    name: str

    def parse(self, path: Path, options: ConvertOptions) -> Document: ...


BackendFactory = Callable[[], ParserBackend]

# Factories are called lazily so that heavy backends (Docling) load only when used.
_BACKENDS: dict[str, BackendFactory] = {}


def register_backend(name: str, factory: BackendFactory) -> None:
    """Register (or replace) a backend factory under `name`."""
    _BACKENDS[name] = factory


def available_backends() -> list[str]:
    return sorted(_BACKENDS)


def get_backend(name: str) -> ParserBackend:
    """Instantiate the backend registered under `name`."""
    try:
        factory = _BACKENDS[name]
    except KeyError:
        known = ", ".join(available_backends()) or "-"
        raise InvalidInputError(
            f"Backend parser tidak dikenal: {name!r}. Backend yang tersedia: {known}."
        ) from None
    return factory()


def _docling_factory() -> ParserBackend:
    # Imported here so that Docling (and its models) load only when this backend is used.
    from caecilia_scribe.parsers.docling_backend import DoclingBackend

    return DoclingBackend()


register_backend("docling", _docling_factory)

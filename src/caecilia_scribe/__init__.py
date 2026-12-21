# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Caecilia Scribe: PDF to AI-ready Markdown converter."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__: str = version("caecilia-scribe")
except PackageNotFoundError:  # pragma: no cover - only when running from an uninstalled tree
    __version__ = "0.0.0+unknown"

__all__ = ["__version__"]

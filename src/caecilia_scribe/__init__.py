# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Caecilia Scribe: PDF to AI-ready Markdown converter."""

from caecilia_scribe._version import __version__
from caecilia_scribe.api import convert
from caecilia_scribe.models import ConvertOptions, ConvertResult

__all__ = ["ConvertOptions", "ConvertResult", "__version__", "convert"]

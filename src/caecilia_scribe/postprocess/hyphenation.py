# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Postprocess rule `hyphenation` (SPEC §6). Stub: passes the document through."""

from __future__ import annotations

from caecilia_scribe.models import ConvertOptions, Document

RULE_ID = "hyphenation"


def apply(doc: Document, opts: ConvertOptions) -> Document:
    return doc

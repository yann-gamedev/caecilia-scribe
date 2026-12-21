# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Exception hierarchy (SPEC §5.3).

Messages passed to these exceptions are shown to end users, so they are written in Indonesian.
"""


class ScribeError(Exception):
    """Base class for all Caecilia Scribe errors."""


class InvalidInputError(ScribeError):
    """Input is missing, not a PDF, too long, or an option value is not usable."""


class EncryptedPdfError(ScribeError):
    """The PDF is encrypted and cannot be opened."""


class ParseError(ScribeError):
    """The parser backend failed to read the PDF (e.g. a corrupt file)."""

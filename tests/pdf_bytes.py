# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0
"""Tiny hand-written PDFs for error-path tests (no PDF library needed)."""

from __future__ import annotations


def _assemble(objects: list[bytes], trailer_extra: bytes = b"") -> bytes:
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R " % (len(objects) + 1) + trailer_extra + b">>\n"
    out += b"startxref\n%d\n%%%%EOF\n" % xref
    return bytes(out)


_PAGES = [
    b"<< /Type /Catalog /Pages 2 0 R >>",
    b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] >>",
]


def blank_pdf() -> bytes:
    """A valid one-page PDF without any text (looks like a scan to the parser)."""
    return _assemble(list(_PAGES))


def encrypted_pdf() -> bytes:
    """A PDF with a Standard security handler whose user password is not empty.

    The /O and /U entries are arbitrary, so opening with an empty password fails exactly
    like a real password-protected file.
    """
    encrypt = b"<< /Filter /Standard /V 1 /R 2 /O <" + b"11" * 32 + b"> /U <" + b"22" * 32
    encrypt += b"> /P -44 >>"
    file_id = b"<" + b"ab" * 16 + b">"
    return _assemble([*_PAGES, encrypt], b"/Encrypt 4 0 R /ID [" + file_id + b" " + file_id + b"] ")


def corrupt_pdf() -> bytes:
    """Starts like a PDF but has no readable structure."""
    return b"%PDF-1.7\nthis file is not really a pdf\n"

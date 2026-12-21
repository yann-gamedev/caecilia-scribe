# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.errors import (
    EncryptedPdfError,
    InvalidInputError,
    ParseError,
    ScribeError,
)


@pytest.mark.parametrize("cls", [InvalidInputError, EncryptedPdfError, ParseError])
def test_errors_share_base_class(cls: type[ScribeError]) -> None:
    assert issubclass(cls, ScribeError)
    assert issubclass(ScribeError, Exception)
    with pytest.raises(ScribeError):
        raise cls("pesan")

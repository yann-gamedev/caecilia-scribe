# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

import pytest

from caecilia_scribe.errors import InvalidInputError
from caecilia_scribe.parsers import base
from caecilia_scribe.parsers.base import ParserBackend, get_backend, register_backend
from tests.fakes import FakeBackend


def test_get_backend_unknown_name_raises() -> None:
    with pytest.raises(InvalidInputError):
        get_backend("does-not-exist")


def test_register_and_get_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(base, "_BACKENDS", dict(base._BACKENDS))
    fake = FakeBackend()
    register_backend("fake", lambda: fake)
    backend = get_backend("fake")
    assert backend is fake
    assert isinstance(backend, ParserBackend)
    assert backend.name == "fake"

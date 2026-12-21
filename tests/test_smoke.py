# Copyright 2026 Christian Bagus Prasetya
# SPDX-License-Identifier: Apache-2.0

from typer.testing import CliRunner

import caecilia_scribe
from caecilia_scribe.cli import app


def test_version_is_not_empty() -> None:
    assert isinstance(caecilia_scribe.__version__, str)
    assert caecilia_scribe.__version__.strip()


def test_cli_info_shows_version() -> None:
    result = CliRunner().invoke(app, ["info"])
    assert result.exit_code == 0
    assert caecilia_scribe.__version__ in result.output


def test_cli_version_flag() -> None:
    result = CliRunner().invoke(app, ["--version"])
    assert result.exit_code == 0
    assert caecilia_scribe.__version__ in result.output

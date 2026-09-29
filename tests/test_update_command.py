"""`praxis update` shells out to pip with the right source; no real install."""
import sys
from unittest import mock

from typer.testing import CliRunner

from praxis.app import app
from praxis.commands.update import DEFAULT_SOURCE


def _fake_run(returncode=0):
    return mock.Mock(return_value=mock.Mock(returncode=returncode))


def test_update_upgrades_from_default_source():
    with mock.patch("praxis.commands.update.subprocess.run", _fake_run()) as run:
        result = CliRunner().invoke(app, ["update"])
    assert result.exit_code == 0
    cmd = run.call_args[0][0]
    assert cmd == [sys.executable, "-m", "pip", "install", "--upgrade", DEFAULT_SOURCE]


def test_update_source_override():
    with mock.patch("praxis.commands.update.subprocess.run", _fake_run()) as run:
        result = CliRunner().invoke(app, ["update", "--source", "."])
    assert result.exit_code == 0
    assert run.call_args[0][0][-1] == "."


def test_update_propagates_pip_failure():
    with mock.patch("praxis.commands.update.subprocess.run", _fake_run(returncode=1)):
        result = CliRunner().invoke(app, ["update"])
    assert result.exit_code == 1


def test_default_source_is_this_distribution_not_the_unrelated_pypi_praxis():
    """`pip install --upgrade praxis` installs a stranger's PyPI package over this one."""
    import re
    from pathlib import Path
    toml = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    assert DEFAULT_SOURCE == re.search(r'^name = "([^"]+)"', toml, re.M).group(1)

"""`praxis --version` prints the CLI version and exits cleanly."""
from typer.testing import CliRunner

from praxis import __version__
from praxis.app import app


def test_version_flag_shows_version():
    result = CliRunner().invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == f"praxis {__version__}"


def test_short_version_flag():
    result = CliRunner().invoke(app, ["-V"])
    assert result.exit_code == 0
    assert __version__ in result.stdout


def test_no_args_still_shows_help():
    result = CliRunner().invoke(app, [])
    assert "Usage" in result.stdout

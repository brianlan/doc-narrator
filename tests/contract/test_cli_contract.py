import pathlib
import textwrap

import pytest
from typer.testing import CliRunner


@pytest.fixture
def cli_app():
    import importlib

    return importlib.import_module("cli.main").app


@pytest.fixture
def runner():
    return CliRunner()


def write_config(path: pathlib.Path, **overrides):
    import yaml

    base = {
        "input_type": "pdf",
        "input_path": "/inputs/manual.pdf",
        "output_path": "/outputs/audio",
        "model_path": "/models/qwen",
    }
    base.update(overrides)
    path.write_text(yaml.safe_dump(base))
    return path


def test_cli_shows_required_commands(cli_app, runner):
    result = runner.invoke(cli_app, ["--help"])
    assert result.exit_code == 0
    help_text = textwrap.dedent(result.stdout)
    for command in ("run", "resume", "validate", "clean"):
        assert command in help_text


def test_validate_requires_existing_config(cli_app, runner, tmp_path):
    cfg_path = tmp_path / "missing.yaml"
    result = runner.invoke(cli_app, ["validate", "--config", str(cfg_path)])
    assert result.exit_code != 0
    assert "Configuration file not found" in result.stdout


def test_validate_requires_existing_model_path(cli_app, runner, tmp_path):
    cfg_path = tmp_path / "config.yaml"
    write_config(cfg_path, model_path=str(tmp_path / "missing-model"))

    result = runner.invoke(cli_app, ["validate", "--config", str(cfg_path)])

    assert result.exit_code != 0
    assert "Model path is not accessible" in result.stdout


def test_validate_success(cli_app, runner, tmp_path):
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    cfg_path = tmp_path / "config.yaml"
    write_config(cfg_path, model_path=str(model_dir))

    result = runner.invoke(cli_app, ["validate", "--config", str(cfg_path)])

    assert result.exit_code == 0
    assert "Configuration is valid" in result.stdout

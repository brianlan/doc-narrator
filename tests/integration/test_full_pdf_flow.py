import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from cli.main import app


@pytest.fixture
def sample_config(tmp_path):
    sample_pdf = Path("tests/fixtures/sample.pdf")
    model_dir = Path("tests/fixtures/model")
    config = {
        "input_type": "pdf",
        "input_path": str(sample_pdf),
        "output_path": str(tmp_path / "outputs"),
        "model_path": str(model_dir),
        "audio_split_seconds": 300,
    }
    config_path = tmp_path / "config.yaml"
    import yaml

    config_path.write_text(yaml.safe_dump(config))
    return config_path


def test_full_flow_requires_implementation(sample_config):
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["run", "--config", str(sample_config)],
    )
    assert result.exit_code != 0
    assert "Starting" in result.stdout

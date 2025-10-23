import json
from pathlib import Path

import pytest
import yaml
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
    config_path.write_text(yaml.safe_dump(config))
    return config_path


def test_full_flow_invokes_pipeline(sample_config, monkeypatch):
    runner = CliRunner()
    transcripts_payload = [{"page_index": 0, "text": "hello world", "language": "en"}]
    audio_payload = [
        {
            "page_index": 0,
            "segment_index": 0,
            "path": "segment.wav",
            "voice": "en-US-TestVoice",
        }
    ]
    invoked = {}

    def fake_execute_pipeline(cfg, job_id, resume=False, checkpoint_manager=None, logger=None):
        invoked["job_id"] = job_id
        output_dir = Path(cfg.output_path)
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "transcripts.json").write_text(
            json.dumps(transcripts_payload, indent=2),
            encoding="utf-8",
        )
        (output_dir / "audio_segments.json").write_text(
            json.dumps(audio_payload, indent=2),
            encoding="utf-8",
        )

    monkeypatch.setattr("cli.main.generate_job_id", lambda: "job-1234")
    monkeypatch.setattr("cli.main.execute_pipeline", fake_execute_pipeline)

    result = runner.invoke(
        app,
        ["run", "--config", str(sample_config)],
    )

    output_dir = Path(yaml.safe_load(Path(sample_config).read_text())["output_path"])
    transcripts = output_dir / "transcripts.json"
    audio_segments = output_dir / "audio_segments.json"

    assert result.exit_code == 0
    assert "Completed narration job job-1234" in result.stdout
    assert invoked["job_id"] == "job-1234"
    assert transcripts.exists()
    assert audio_segments.exists()
    assert json.loads(transcripts.read_text()) == transcripts_payload
    assert json.loads(audio_segments.read_text()) == audio_payload


def test_run_stops_on_retry_exhaustion(sample_config, monkeypatch):
    runner = CliRunner()

    def fake_execute_pipeline(cfg, job_id, resume=False, checkpoint_manager=None, logger=None):
        raise RuntimeError("Retry limit reached")

    monkeypatch.setattr("cli.main.generate_job_id", lambda: "job-9999")
    monkeypatch.setattr("cli.main.execute_pipeline", fake_execute_pipeline)

    result = runner.invoke(
        app,
        ["run", "--config", str(sample_config)],
    )

    assert result.exit_code != 0
    assert "Failed narration job job-9999: Retry limit reached" in result.stderr

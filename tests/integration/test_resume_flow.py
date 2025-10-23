import json
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from checkpoints.manager import CheckpointManager
from cli.main import app


@pytest.fixture
def sample_config(tmp_path):
    config = {
        "input_type": "pdf",
        "input_path": "tests/fixtures/sample.pdf",
        "output_path": str(tmp_path / "outputs"),
        "model_path": "tests/fixtures/model",
    }
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config))
    return config_path


def test_resume_flow_invokes_pipeline(sample_config, monkeypatch):
    runner = CliRunner()
    transcripts_payload = [{"page_index": 1, "text": "resumed text", "language": "en"}]
    audio_payload = [
        {
            "page_index": 1,
            "segment_index": 0,
            "path": "segment.wav",
            "voice": "en-US-Resume",
        }
    ]

    output_dir = Path(yaml.safe_load(Path(sample_config).read_text())['output_path'])
    manager = CheckpointManager(output_dir / "checkpoints.db")
    manager.initialize_job(
        job_id="job-resume-1",
        total_pages=3,
        config_snapshot={"output_path": str(output_dir)},
    )
    manager.mark_page_complete("job-resume-1", 0, stage="audio")

    def fake_execute_pipeline(cfg, job_id, resume=False, checkpoint_manager=None, logger=None):
        assert resume is True
        assert job_id == "job-resume-1"
        assert checkpoint_manager is not None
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

    monkeypatch.setattr("cli.main.execute_pipeline", fake_execute_pipeline)

    result = runner.invoke(
        app,
        ["resume", "job-resume-1", "--config", str(sample_config)],
    )

    output_dir = Path(yaml.safe_load(Path(sample_config).read_text())["output_path"])

    assert result.exit_code == 0
    assert "Resuming job job-resume-1" in result.stdout
    assert (output_dir / "transcripts.json").exists()
    assert (output_dir / "audio_segments.json").exists()


def test_resume_uses_checkpoint_snapshot_when_config_missing(tmp_path, monkeypatch):
    runner = CliRunner()
    output_dir = tmp_path / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = output_dir / "checkpoints.db"
    model_dir = tmp_path / "model"
    model_dir.mkdir()

    snapshot = {
        "input_type": "pdf",
        "input_path": str(tmp_path / "inputs" / "manual.pdf"),
        "output_path": str(output_dir),
        "model_path": str(model_dir),
    }

    manager = CheckpointManager(checkpoint_path)
    manager.initialize_job("job-from-snapshot", total_pages=1, config_snapshot=snapshot)
    manager.mark_page_complete("job-from-snapshot", 0, stage="audio")

    captured = {}

    def fake_execute_pipeline(cfg, job_id, resume=False, checkpoint_manager=None, logger=None):
        captured["job_id"] = job_id
        captured["config"] = cfg
        return None

    monkeypatch.setattr("cli.main.execute_pipeline", fake_execute_pipeline)

    result = runner.invoke(
        app,
        ["resume", "job-from-snapshot", "--checkpoint-db", str(checkpoint_path)],
    )

    assert result.exit_code == 0
    assert "Resuming job job-from-snapshot" in result.stdout
    assert captured["job_id"] == "job-from-snapshot"
    cfg = captured["config"]
    assert str(cfg.output_path) == str(output_dir)

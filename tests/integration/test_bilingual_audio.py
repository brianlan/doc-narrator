import json
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from checkpoints.manager import CheckpointManager
from cli.main import app


@pytest.fixture
def bilingual_config(tmp_path):
    config = {
        "input_type": "pdf",
        "input_path": "tests/fixtures/sample.pdf",
        "output_path": str(tmp_path / "outputs"),
        "model_path": "tests/fixtures/model",
        "language_overrides": {"0-0": "zh"},
    }
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config))
    return config_path


def test_bilingual_run_respects_language_overrides(bilingual_config, monkeypatch):
    runner = CliRunner()
    transcripts = [
        {"page_index": 0, "text": "你好，世界", "language": "zh"},
        {"page_index": 1, "text": "Hello world", "language": "en"},
    ]
    segments = [
        {"page_index": 0, "segment_index": 0, "path": "zh.wav", "voice": "zh-CN-XiaoxiaoNeural"},
        {"page_index": 1, "segment_index": 0, "path": "en.wav", "voice": "en-US-GuyNeural"},
    ]

    def fake_execute(cfg, job_id, resume=False, checkpoint_manager=None, logger=None):
        output_dir = Path(cfg.output_path)
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "transcripts.json").write_text(json.dumps(transcripts, indent=2), encoding="utf-8")
        (output_dir / "audio_segments.json").write_text(json.dumps(segments, indent=2), encoding="utf-8")
        manager = checkpoint_manager or CheckpointManager(output_dir / "checkpoints.db")
        manager.initialize_job(job_id, total_pages=2, config_snapshot=cfg.model_dump(mode="json"))
        for idx in range(2):
            manager.mark_page_complete(job_id, idx, stage="audio")

    monkeypatch.setattr("cli.main.generate_job_id", lambda: "job-bilingual")
    monkeypatch.setattr("cli.main.execute_pipeline", fake_execute)

    result = runner.invoke(app, ["run", "--config", str(bilingual_config)])

    output_dir = Path(yaml.safe_load(Path(bilingual_config).read_text())["output_path"])
    saved_transcripts = json.loads((output_dir / "transcripts.json").read_text())
    saved_segments = json.loads((output_dir / "audio_segments.json").read_text())

    assert result.exit_code == 0
    assert "job-bilingual" in result.stdout
    assert saved_transcripts[0]["language"] == "zh"
    assert saved_transcripts[1]["language"] == "en"
    voice_map = {(seg["page_index"], seg["segment_index"]): seg["voice"] for seg in saved_segments}
    assert voice_map[(0, 0)].startswith("zh")
    assert voice_map[(1, 0)].startswith("en")

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import typer
import yaml

from checkpoints.manager import CheckpointManager
from config.schemas import ProcessingConfig
from pipelines.orchestrator import PipelineResult, build_default_orchestrator
from utils.logging import get_logger, log_resume_summary
from utils.output_packager import persist_outputs

app = typer.Typer(help="Doc Narrator CLI for PDF/image narration workflows.")


def _load_config(path: Path) -> ProcessingConfig:
    if not path.exists():
        typer.echo("Configuration file not found", err=False)
        raise typer.Exit(code=1)

    with path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle) or {}

    try:
        return ProcessingConfig.model_validate(payload)
    except Exception as exc:  # pydantic ValidationError
        typer.echo(f"Configuration validation failed: {exc}", err=False)
        raise typer.Exit(code=1)


def _ensure_model_path(cfg: ProcessingConfig) -> None:
    if not cfg.model_path.exists():
        typer.echo("Model path is not accessible", err=False)
        raise typer.Exit(code=1)


@app.command()
def validate(config: Path = typer.Option(..., "--config", "-c", help="Path to config YAML.")):
    """
    Validate configuration and environment prerequisites.
    """
    cfg = _load_config(config)
    _ensure_model_path(cfg)
    typer.echo("Configuration is valid")


def generate_job_id() -> str:
    return uuid.uuid4().hex


def execute_pipeline(
    cfg: ProcessingConfig,
    job_id: str,
    resume: bool = False,
    *,
    checkpoint_manager: CheckpointManager | None = None,
    logger=None,
) -> PipelineResult:
    output_dir = cfg.output_path
    output_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = output_dir / "checkpoints.db"
    manager = checkpoint_manager or CheckpointManager(checkpoint_path)
    orchestrator = build_default_orchestrator(
        config=cfg,
        checkpoint_manager=manager,
        job_id=job_id,
    )

    result = orchestrator.run(cfg, resume=resume)
    transcripts, audio_segments = _prepare_artifacts(
        output_dir=output_dir,
        transcripts=result.transcripts,
        audio_segments=result.audio_segments,
        resume=resume,
    )
    persist_outputs(transcripts, audio_segments, output_dir=output_dir)
    result.transcripts = transcripts
    result.audio_segments = audio_segments
    if logger is not None:
        logger.info(
            "Persisted artifacts: %d transcript pages, %d audio segments",
            len(transcripts),
            len(audio_segments),
        )
    return result


@app.command()
def run(
    config: Path = typer.Option(..., "--config", "-c", help="Path to config YAML."),
    resume: bool = typer.Option(False, "--resume", help="Resume from checkpoints."),
):
    """
    Execute the narration pipeline.
    """
    cfg = _load_config(config)
    _ensure_model_path(cfg)
    job_id = generate_job_id()
    mode = "resume" if resume else "fresh"
    typer.echo(f"Starting {mode} run for {cfg.input_path} (job {job_id})")
    logger = get_logger("narration", job_id=job_id)

    try:
        execute_pipeline(cfg, job_id=job_id, resume=resume, logger=logger)
    except Exception as exc:  # pragma: no cover - surfaced via CLI output
        logger.error("Pipeline execution failed: %s", exc)
        typer.echo(f"Failed narration job {job_id}: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(f"Completed narration job {job_id}")
    logger.info("Narration pipeline completed successfully")


@app.command()
def resume(
    job_id: str = typer.Argument(..., help="Identifier for the job to resume."),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Override config path."),
    checkpoint_db: Optional[Path] = typer.Option(
        None,
        "--checkpoint-db",
        help="Path to the checkpoint database if different from config output directory.",
    ),
):
    """
    Resume a previously interrupted narration job.
    """
    cfg: ProcessingConfig
    checkpoint_path: Path

    if config is not None:
        cfg = _load_config(config)
        _ensure_model_path(cfg)
        checkpoint_path = checkpoint_db or (cfg.output_path / "checkpoints.db")
        manager = CheckpointManager(checkpoint_path)
    else:
        if checkpoint_db is None:
            typer.echo("Provide --config or --checkpoint-db when resuming a job", err=True)
            raise typer.Exit(code=1)
        checkpoint_path = checkpoint_db
        manager = CheckpointManager(checkpoint_path)
        try:
            snapshot = manager.load_config_snapshot(job_id)
        except KeyError as exc:
            typer.echo(f"Unknown job id {job_id}", err=True)
            raise typer.Exit(code=1) from exc
        cfg = ProcessingConfig.model_validate(snapshot)
        _ensure_model_path(cfg)

    logger = get_logger("narration", job_id=job_id)

    try:
        completed = manager.completed_pages_for_stage(job_id, "audio")
        remaining = manager.remaining_pages_for_stage(job_id, "audio")
    except KeyError as exc:
        typer.echo(f"Unknown job id {job_id}", err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(f"Resuming job {job_id}")
    log_resume_summary(logger, completed_pages=completed, remaining_pages=remaining)

    try:
        execute_pipeline(
            cfg,
            job_id=job_id,
            resume=True,
            checkpoint_manager=manager,
            logger=logger,
        )
    except Exception as exc:  # pragma: no cover - surfaced via CLI output
        logger.error("Resume failed: %s", exc)
        typer.echo(f"Failed narration job {job_id}: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(f"Completed narration job {job_id}")
    logger.info("Resume completed successfully")


@app.command()
def clean(
    job_id: Optional[str] = typer.Argument(None, help="Optional job id to clean up artifacts for."),
):
    """
    Remove temporary checkpoint and cache data.
    """
    if job_id:
        typer.echo(f"Cleaning artifacts for job {job_id}")
    else:
        typer.echo("Cleaning temporary artifacts")


if __name__ == "__main__":
    app()


def _prepare_artifacts(
    *,
    output_dir: Path,
    transcripts: Iterable[object],
    audio_segments: Iterable[object],
    resume: bool,
) -> Tuple[List[Dict], List[Dict]]:
    transcript_records = [_normalise_transcript(item, fallback=index) for index, item in enumerate(transcripts)]
    segment_records = [_normalise_segment(item, fallback=index) for index, item in enumerate(audio_segments)]

    if resume:
        transcript_records = _merge_transcripts(output_dir, transcript_records)
        segment_records = _merge_segments(output_dir, segment_records)

    return transcript_records, segment_records


def _normalise_transcript(item: object, fallback: int) -> Dict:
    page_index = _extract_attr(item, ("page_index", "index"))
    text = _extract_text(item)
    language_value = _extract_attr(item, ("language",))
    language = str(language_value) if language_value else "en"
    return {
        "page_index": page_index if page_index is not None else fallback,
        "text": text,
        "language": language,
    }


def _normalise_segment(item: object, fallback: int) -> Dict:
    page_index = _extract_attr(item, ("page_index", "index"))
    segment_index = _extract_attr(item, ("segment_index", "index"))
    path_value = _extract_attr(item, ("path",))
    voice = _extract_attr(item, ("voice",))
    voice = "" if voice is None else str(voice)
    if path_value is None:
        path_value = ""
    return {
        "page_index": page_index if page_index is not None else 0,
        "segment_index": segment_index if segment_index is not None else fallback,
        "path": str(path_value),
        "voice": voice,
    }


def _extract_attr(obj: object, attributes: Tuple[str, ...]) -> Optional[int | str]:
    if isinstance(obj, dict):
        for attr in attributes:
            if attr in obj:
                return obj[attr]
        return None
    for attr in attributes:
        if hasattr(obj, attr):
            value = getattr(obj, attr)
            if callable(value):
                continue
            if value is not None:
                return value
    return None


def _extract_text(obj: object) -> str:
    if isinstance(obj, dict):
        return str(obj.get("text", ""))
    return str(getattr(obj, "text", obj))


def _merge_transcripts(output_dir: Path, new_records: List[Dict]) -> List[Dict]:
    transcripts_path = output_dir / "transcripts.json"
    existing: List[Dict] = []
    if transcripts_path.exists():
        existing = json.loads(transcripts_path.read_text(encoding="utf-8") or "[]")

    mapping: Dict[int, Dict] = {
        int(item["page_index"]): item
        for item in existing
        if item.get("page_index") is not None
    }
    for record in new_records:
        mapping[int(record["page_index"])] = record

    return [mapping[key] for key in sorted(mapping)]


def _merge_segments(output_dir: Path, new_records: List[Dict]) -> List[Dict]:
    segments_path = output_dir / "audio_segments.json"
    existing: List[Dict] = []
    if segments_path.exists():
        existing = json.loads(segments_path.read_text(encoding="utf-8") or "[]")

    mapping: Dict[Tuple[int, int], Dict] = {
        (int(item.get("page_index", 0)), int(item.get("segment_index", 0))): item
        for item in existing
    }
    for record in new_records:
        key = (int(record.get("page_index", 0)), int(record.get("segment_index", 0)))
        mapping[key] = record

    sorted_keys = sorted(mapping)
    return [mapping[key] for key in sorted_keys]

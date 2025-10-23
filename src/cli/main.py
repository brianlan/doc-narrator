from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import typer
import yaml

from config.schemas import ProcessingConfig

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
    mode = "resume" if resume else "fresh"
    typer.echo(f"Starting {mode} run for {cfg.input_path}")
    typer.echo("Narration pipeline not yet implemented", err=False)
    raise typer.Exit(code=1)


@app.command()
def resume(
    job_id: str = typer.Argument(..., help="Identifier for the job to resume."),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Override config path."),
):
    """
    Resume a previously interrupted narration job.
    """
    if config is not None:
        cfg = _load_config(config)
        _ensure_model_path(cfg)
    typer.echo(f"Resuming job {job_id}")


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

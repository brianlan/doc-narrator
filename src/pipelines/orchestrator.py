"""Pipeline orchestrator coordinating ingest, extraction, and synthesis stages."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, List, Protocol


class IngestStage(Protocol):  # pragma: no cover - structural type for typing only
    def process(self, config: Any) -> Iterable[Any]:
        ...


class ExtractStage(Protocol):  # pragma: no cover
    def process(self, config: Any, pages: Iterable[Any]) -> Iterable[Any]:
        ...


class SynthesizeStage(Protocol):  # pragma: no cover
    def process(self, config: Any, pages: Iterable[Any], transcripts: Iterable[Any]) -> Iterable[Any]:
        ...


class CheckpointWriter(Protocol):  # pragma: no cover
    def mark_stage(self, job_id: str, stage: str) -> None:
        ...

    def mark_page_complete(self, job_id: str, page_index: int, stage: str) -> None:
        ...


@dataclass
class PipelineResult:
    transcripts: List[Any]
    audio_segments: List[Any]


class PipelineOrchestrator:
    def __init__(
        self,
        ingest_stage: IngestStage,
        extract_stage: ExtractStage,
        synthesize_stage: SynthesizeStage,
        checkpoint_manager: CheckpointWriter,
        job_id: str,
    ) -> None:
        self._ingest = ingest_stage
        self._extract = extract_stage
        self._synthesize = synthesize_stage
        self._checkpoints = checkpoint_manager
        self._job_id = job_id

    def run(self, config: Any) -> PipelineResult:
        pages = list(self._ingest.process(config))
        self._checkpoints.mark_stage(self._job_id, "images")

        transcripts = list(self._extract.process(config, pages=pages))
        for idx, _ in enumerate(transcripts):
            self._checkpoints.mark_page_complete(self._job_id, idx, stage="text")
        self._checkpoints.mark_stage(self._job_id, "text")

        audio_segments = list(
            self._synthesize.process(config, pages=pages, transcripts=transcripts)
        )
        for idx, _ in enumerate(audio_segments):
            self._checkpoints.mark_page_complete(self._job_id, idx, stage="audio")
        self._checkpoints.mark_stage(self._job_id, "audio")

        return PipelineResult(transcripts=transcripts, audio_segments=audio_segments)


__all__ = ["PipelineOrchestrator", "PipelineResult"]

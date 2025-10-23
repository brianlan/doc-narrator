"""Pipeline orchestrator coordinating ingest, extraction, and synthesis stages."""

from __future__ import annotations

from collections.abc import Iterable as IterableABC
from dataclasses import dataclass
from itertools import count
from pathlib import Path
import re
from typing import Any, Callable, Dict, Iterable, List, Protocol

from config.schemas import ProcessingConfig
from pipelines.image_ingest import collect_ordered_images
from pipelines.pdf_ingest import render_pdf_to_images
from pipelines.tts_synthesis import AudioSegment, TranscribedPage as TtsTranscribedPage, synthesize_audio_segments
from pipelines.vlm_extraction import TranscribedPage, extract_major_text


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

    def run(self, config: Any, *, resume: bool = False) -> PipelineResult:
        pages = list(self._invoke_stage(self._ingest, "images", config))
        initializer = getattr(self._checkpoints, "initialize_job", None)
        if callable(initializer) and not resume:
            initializer(
                self._job_id,
                total_pages=len(pages),
                config_snapshot=_snapshot_config(config),
            )
        self._checkpoints.mark_stage(self._job_id, "images")

        pending_indices = list(range(len(pages)))
        if resume:
            remaining_for_stage = getattr(self._checkpoints, "remaining_pages_for_stage", None)
            if callable(remaining_for_stage):
                try:
                    pending_indices = sorted(remaining_for_stage(self._job_id, "audio"))
                except KeyError:
                    pending_indices = list(range(len(pages)))

        pending_pages = [pages[idx] for idx in pending_indices]

        if not pending_pages:
            self._checkpoints.mark_stage(self._job_id, "text")
            self._checkpoints.mark_stage(self._job_id, "audio")
            return PipelineResult(transcripts=[], audio_segments=[])

        transcripts = list(
            self._invoke_stage(
                self._extract,
                "text",
                config,
                pages=pending_pages,
            )
        )
        for idx, (page, transcript) in enumerate(zip(pending_pages, transcripts)):
            page_index = _coerce_page_index(page, transcript, fallback=pending_indices[idx])
            self._checkpoints.mark_page_complete(self._job_id, page_index, stage="text")
        self._checkpoints.mark_stage(self._job_id, "text")

        audio_segments = list(
            self._invoke_stage(
                self._synthesize,
                "audio",
                config,
                pages=pending_pages,
                transcripts=transcripts,
            )
        )
        for idx, (page, segment) in enumerate(zip(pending_pages, audio_segments)):
            page_index = _coerce_page_index(page, segment, fallback=pending_indices[idx])
            self._checkpoints.mark_page_complete(self._job_id, page_index, stage="audio")
        self._checkpoints.mark_stage(self._job_id, "audio")

        return PipelineResult(transcripts=transcripts, audio_segments=audio_segments)

    def _invoke_stage(
        self,
        stage: Any,
        stage_name: str,
        config: Any,
        **kwargs: Any,
    ) -> Iterable[Any]:
        retry_limit = max(0, int(getattr(config, "max_retries", 3)))
        attempts = 0
        while True:
            try:
                processor = getattr(stage, "process")
                result = processor(config, **kwargs)
                if isinstance(result, IterableABC) and not isinstance(result, (str, bytes)):
                    return list(result)
                return [result]
            except Exception as exc:  # pragma: no cover - exercised via tests
                if attempts >= retry_limit:
                    raise RuntimeError(f"{stage_name} stage failed after {retry_limit + 1} attempts") from exc
                attempts += 1


def _snapshot_config(config: Any) -> Any:
    if hasattr(config, "model_dump"):
        return config.model_dump(mode="json")
    if isinstance(config, dict):
        return config
    return {"config": repr(config)}


def _coerce_page_index(page: Any, artifact: Any, fallback: int) -> int:
    for candidate in (artifact, page):
        if candidate is None:
            continue
        if hasattr(candidate, "page_index"):
            value = getattr(candidate, "page_index")
            if callable(value):
                value = None
            if value is not None:
                return int(value)
        if hasattr(candidate, "index"):
            value = getattr(candidate, "index")
            if callable(value):
                value = None
            if value is not None:
                return int(value)
    return fallback


_CJK_PATTERN = re.compile("[\u3400-\u9fff]")


def _contains_cjk(text: str) -> bool:
    if not text:
        return False
    return bool(_CJK_PATTERN.search(text))


def _expand_language_overrides(overrides: Dict[str, str]) -> Dict[int, str]:
    mapping: Dict[int, str] = {}
    for key, language in overrides.items():
        lang_code = (language or "en").strip().lower() or "en"
        if "-" in key:
            start_str, end_str = key.split("-", 1)
        else:
            start_str = end_str = key
        try:
            start = int(start_str)
            end = int(end_str)
        except ValueError:
            continue
        if start < 0 or end < start:
            continue
        for index in range(start, end + 1):
            mapping[index] = lang_code
    return mapping


class NarrationIngestStage:
    def __init__(
        self,
        image_output_dir: Path,
        pdf_renderer: Callable[[ProcessingConfig, Path], Iterable[Any]] = render_pdf_to_images,
        image_collector: Callable[[ProcessingConfig], Iterable[Any]] = collect_ordered_images,
    ) -> None:
        self._image_output_dir = image_output_dir
        self._pdf_renderer = pdf_renderer
        self._image_collector = image_collector

    def process(self, config: ProcessingConfig) -> Iterable[Any]:
        if config.input_type == "pdf":
            return self._pdf_renderer(config, output_dir=self._image_output_dir)
        return self._image_collector(config)


class NarrationExtractStage:
    def __init__(
        self,
        extractor_factory: Callable[[ProcessingConfig], Callable[[str], str]],
        language_resolver_factory: Callable[[ProcessingConfig], Callable[[int, str], str]] | None = None,
    ) -> None:
        self._extractor_factory = extractor_factory
        self._language_resolver_factory = language_resolver_factory

    def process(self, config: ProcessingConfig, pages: Iterable[Any]) -> List[TranscribedPage]:
        extractor = self._extractor_factory(config)
        language_resolver = (
            self._language_resolver_factory(config)
            if self._language_resolver_factory is not None
            else None
        )
        return list(
            extract_major_text(
                pages=pages,
                extractor=extractor,
                language_resolver=language_resolver,
            )
        )


class NarrationSynthesizeStage:
    def __init__(
        self,
        audio_output_dir: Path,
        synthesizer_factory: Callable[[ProcessingConfig], Callable[[str, str], Path]],
        voice_resolver_factory: Callable[[ProcessingConfig], Callable[[TtsTranscribedPage], str]],
    ) -> None:
        self._audio_output_dir = audio_output_dir
        self._synthesizer_factory = synthesizer_factory
        self._voice_resolver_factory = voice_resolver_factory

    def process(
        self,
        config: ProcessingConfig,
        pages: Iterable[Any],
        transcripts: Iterable[TranscribedPage],
    ) -> List[AudioSegment]:
        synthesizer = self._synthesizer_factory(config)
        voice_resolver = self._voice_resolver_factory(config)
        return list(
            synthesize_audio_segments(
                transcripts=transcripts,
                synthesizer=synthesizer,
                split_threshold=config.audio_split_seconds,
                voice_resolver=voice_resolver,
            )
        )


def default_extractor_factory() -> Callable[[ProcessingConfig], Callable[[str], str]]:
    def factory(config: ProcessingConfig) -> Callable[[str], str]:
        def extractor(image_path: str) -> str:
            path = Path(image_path)
            return f"Transcription for {path.name}"

        return extractor

    return factory


def default_language_resolver_factory() -> Callable[[ProcessingConfig], Callable[[int, str], str]]:
    def factory(config: ProcessingConfig) -> Callable[[int, str], str]:
        overrides = _expand_language_overrides(config.language_overrides)

        def resolver(page_index: int, text: str) -> str:
            if page_index in overrides:
                return overrides[page_index]
            if _contains_cjk(text):
                return "zh"
            return "en"

        return resolver

    return factory


def default_voice_resolver_factory() -> Callable[[ProcessingConfig], Callable[[TtsTranscribedPage], str]]:
    voice_map = {
        "zh": "zh-CN-XiaoxiaoNeural",
        "en": "en-US-GuyNeural",
    }

    def factory(config: ProcessingConfig) -> Callable[[TtsTranscribedPage], str]:
        overrides = {language.lower(): voice for language, voice in config.voice_overrides.items()}

        def resolver(page: TtsTranscribedPage) -> str:
            language = (getattr(page, "language", "en") or "en").lower()
            if language in overrides:
                return overrides[language]
            return voice_map.get(language, voice_map["en"])

        return resolver

    return factory


def default_synthesizer_factory(audio_output_dir: Path) -> Callable[[ProcessingConfig], Callable[[str, str], Path]]:
    def factory(config: ProcessingConfig) -> Callable[[str, str], Path]:
        audio_output_dir.mkdir(parents=True, exist_ok=True)
        sequence = count()

        def synthesizer(text: str, voice: str) -> Path:  # pragma: no cover - thin wrapper
            index = next(sequence)
            filename = f"segment_{index:04d}.wav"
            target = audio_output_dir / filename
            target.write_text(text or "", encoding="utf-8")
            return target

        return synthesizer

    return factory


def build_default_orchestrator(
    config: ProcessingConfig,
    checkpoint_manager: CheckpointWriter,
    job_id: str,
    *,
    extractor_factory: Callable[[ProcessingConfig], Callable[[str], str]] | None = None,
    synthesizer_factory: Callable[[ProcessingConfig], Callable[[str, str], Path]] | None = None,
    language_resolver_factory: Callable[[ProcessingConfig], Callable[[int, str], str]] | None = None,
    voice_resolver_factory: Callable[[ProcessingConfig], Callable[[TtsTranscribedPage], str]] | None = None,
) -> PipelineOrchestrator:
    images_dir = config.output_path / "images"
    audio_dir = config.output_path / "audio"
    extractor_factory = extractor_factory or default_extractor_factory()
    synthesizer_factory = synthesizer_factory or default_synthesizer_factory(audio_dir)
    language_resolver_factory = language_resolver_factory or default_language_resolver_factory()
    voice_resolver_factory = voice_resolver_factory or default_voice_resolver_factory()

    ingest_stage = NarrationIngestStage(image_output_dir=images_dir)
    extract_stage = NarrationExtractStage(
        extractor_factory=extractor_factory,
        language_resolver_factory=language_resolver_factory,
    )
    synthesize_stage = NarrationSynthesizeStage(
        audio_output_dir=audio_dir,
        synthesizer_factory=synthesizer_factory,
        voice_resolver_factory=voice_resolver_factory,
    )

    return PipelineOrchestrator(
        ingest_stage=ingest_stage,
        extract_stage=extract_stage,
        synthesize_stage=synthesize_stage,
        checkpoint_manager=checkpoint_manager,
        job_id=job_id,
    )


__all__ = [
    "PipelineOrchestrator",
    "PipelineResult",
    "build_default_orchestrator",
    "default_extractor_factory",
    "default_language_resolver_factory",
    "default_synthesizer_factory",
    "default_voice_resolver_factory",
]

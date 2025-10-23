
"""Utilities for persisting narration outputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable


def persist_outputs(transcripts: Iterable, audio_segments: Iterable, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    transcript_payload = [
        {
            "page_index": _resolve_page_index(item),
            "text": _resolve_text(item),
            "language": _resolve_language(item),
        }
        for item in transcripts
    ]
    (output_dir / "transcripts.json").write_text(json.dumps(transcript_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    segment_payload = [
        {
            "page_index": _resolve_page_index(segment),
            "segment_index": _resolve_segment_index(segment),
            "path": _resolve_path(segment),
            "voice": _resolve_voice(segment),
        }
        for segment in audio_segments
    ]
    (output_dir / "audio_segments.json").write_text(json.dumps(segment_payload, indent=2, ensure_ascii=False), encoding="utf-8")


__all__ = ["persist_outputs"]


def _resolve_page_index(item: object) -> int | None:
    if isinstance(item, dict):
        value = item.get("page_index", item.get("index"))
        return int(value) if value is not None else None
    if hasattr(item, "page_index"):
        value = getattr(item, "page_index")
        return int(value) if value is not None else None
    if hasattr(item, "index"):
        value = getattr(item, "index")
        return int(value) if value is not None else None
    return None


def _resolve_text(item: object) -> str:
    if isinstance(item, dict):
        return str(item.get("text", ""))
    return str(getattr(item, "text", ""))


def _resolve_language(item: object) -> str:
    if isinstance(item, dict):
        return str(item.get("language", "")) or "en"
    value = getattr(item, "language", "")
    return str(value) or "en"


def _resolve_segment_index(item: object) -> int | None:
    if isinstance(item, dict):
        value = item.get("segment_index", item.get("index"))
        return int(value) if value is not None else None
    if hasattr(item, "segment_index"):
        value = getattr(item, "segment_index")
        return int(value) if value is not None else None
    if hasattr(item, "index"):
        value = getattr(item, "index")
        return int(value) if value is not None else None
    return None


def _resolve_path(item: object) -> str:
    if isinstance(item, dict):
        value = item.get("path", "")
        return str(value)
    value = getattr(item, "path", "")
    return str(value)


def _resolve_voice(item: object) -> str:
    if isinstance(item, dict):
        value = item.get("voice", "")
        return str(value)
    value = getattr(item, "voice", "")
    return str(value)

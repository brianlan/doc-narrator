
"""Utilities for persisting narration outputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable


def persist_outputs(transcripts: Iterable, audio_segments: Iterable, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    transcript_payload = [
        {"page_index": getattr(item, "index", getattr(item, "page_index", None)), "text": getattr(item, "text", "")}
        for item in transcripts
    ]
    (output_dir / "transcripts.json").write_text(json.dumps(transcript_payload, indent=2), encoding="utf-8")

    segment_payload = [
        {
            "page_index": getattr(segment, "page_index", None),
            "segment_index": getattr(segment, "segment_index", None),
            "path": str(getattr(segment, "path", "")),
        }
        for segment in audio_segments
    ]
    (output_dir / "audio_segments.json").write_text(json.dumps(segment_payload, indent=2), encoding="utf-8")


__all__ = ["persist_outputs"]

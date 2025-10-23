
"""Text-to-speech synthesis helpers."""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from pathlib import Path
from typing import Callable, Iterable, List

from pipelines.vlm_extraction import TranscribedPage


@dataclass
class AudioSegment:
    page_index: int
    segment_index: int
    path: Path
    voice: str


def synthesize_audio_segments(
    transcripts: Iterable[TranscribedPage],
    synthesizer: Callable[[str, str], Path],
    split_threshold: int,
    voice_resolver: Callable[[TranscribedPage], str],
) -> List[AudioSegment]:
    segments: List[AudioSegment] = []
    for page in transcripts:
        text = page.text
        if not text:
            continue
        chunk_count = max(1, ceil(len(text) / split_threshold))
        chunk_size = max(1, len(text) // chunk_count)
        voice = voice_resolver(page)
        for idx in range(chunk_count):
            start = idx * chunk_size
            end = None if idx == chunk_count - 1 else (idx + 1) * chunk_size
            chunk = text[start:end]
            if not chunk.strip():
                continue
            audio_path = synthesizer(chunk, voice)
            segments.append(
                AudioSegment(page_index=page.index, segment_index=idx, path=audio_path, voice=voice)
            )
    return segments


__all__ = ["TranscribedPage", "AudioSegment", "synthesize_audio_segments"]

"""VLM extraction pipeline utilities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional


@dataclass
class TranscribedPage:
    index: int
    text: str
    language: str = "en"


NOISE_KEYWORDS = {"header", "footer"}


def _strip_noise(text: str) -> str:
    lines = []
    for line in text.splitlines():
        normalised = line.strip()
        if not normalised:
            continue
        lower = normalised.lower()
        if any(keyword in lower for keyword in NOISE_KEYWORDS):
            continue
        lines.append(normalised)
    return "\n".join(lines)


def extract_major_text(
    pages: Iterable,
    extractor: Callable[[str], str],
    language_resolver: Optional[Callable[[int, str], str]] = None,
) -> List[TranscribedPage]:
    transcripts: List[TranscribedPage] = []
    for page in pages:
        raw_text = extractor(str(page.image_path))
        cleaned = _strip_noise(raw_text)
        language = "en"
        if language_resolver is not None:
            try:
                language = language_resolver(page.index, cleaned)
            except Exception:  # pragma: no cover - language resolver is best-effort
                language = "en"
        transcripts.append(TranscribedPage(index=page.index, text=cleaned, language=language))
    return transcripts


__all__ = ["TranscribedPage", "extract_major_text"]


"""Image folder ingestion pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

from config.schemas import ProcessingConfig


SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


@dataclass
class PageImage:
    index: int
    image_path: Path


def _sort_key(path: Path) -> tuple:
    stem = path.stem
    digits = ''.join(ch for ch in stem if ch.isdigit())
    number = int(digits) if digits else float('inf')
    return (number, stem)


def collect_ordered_images(config: ProcessingConfig) -> List[PageImage]:
    input_dir = Path(config.input_path)
    if not input_dir.exists():
        raise FileNotFoundError(f"Image folder not found: {input_dir}")

    candidates = [p for p in input_dir.iterdir() if p.suffix.lower() in SUPPORTED_EXTENSIONS]
    ordered = sorted(candidates, key=_sort_key)
    return [PageImage(index=idx, image_path=path) for idx, path in enumerate(ordered)]


__all__ = ["PageImage", "collect_ordered_images"]

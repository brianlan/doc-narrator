
"""PDF ingestion pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

from pdf2image import convert_from_path

from config.schemas import ProcessingConfig


@dataclass
class PageImage:
    index: int
    image_path: Path


def render_pdf_to_images(config: ProcessingConfig, output_dir: Path) -> List[PageImage]:
    output_dir.mkdir(parents=True, exist_ok=True)
    images = convert_from_path(
        str(config.input_path),
        dpi=config.dpi,
        fmt="png",
        thread_count=config.batch_size,
    )
    page_images: List[PageImage] = []
    for idx, page in enumerate(images):
        image_path = output_dir / f"page_{idx:04d}.png"
        page.save(image_path, "PNG")
        page_images.append(PageImage(index=idx, image_path=image_path))
    return page_images


__all__ = ["PageImage", "render_pdf_to_images"]

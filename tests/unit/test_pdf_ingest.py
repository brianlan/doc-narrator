from pathlib import Path
import importlib

import pytest

from config.schemas import ProcessingConfig


@pytest.fixture
def pdf_module():
    return importlib.import_module("pipelines.pdf_ingest")


@pytest.fixture
def sample_pdf_path() -> Path:
    return Path("tests/fixtures/sample.pdf")


def test_render_pdf_to_images_returns_ordered_pngs(tmp_path, pdf_module, sample_pdf_path):
    cfg = ProcessingConfig(
        input_type="pdf",
        input_path=sample_pdf_path,
        output_path=tmp_path / "out",
        model_path=Path("tests/fixtures/model"),
    )

    pages = pdf_module.render_pdf_to_images(config=cfg, output_dir=tmp_path)

    assert [page.index for page in pages] == [0]
    assert pages[0].image_path.suffix == ".png"
    assert pages[0].image_path.exists()

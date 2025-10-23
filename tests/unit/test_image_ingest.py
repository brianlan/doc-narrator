from pathlib import Path
import importlib

import pytest

from config.schemas import ProcessingConfig


@pytest.fixture
def image_module():
    return importlib.import_module("pipelines.image_ingest")


def test_collect_image_folder_preserves_sorted_order(tmp_path, image_module):
    image_dir = tmp_path / "images"
    image_dir.mkdir()
    for name in ["page_02.png", "page_01.png", "page_10.png"]:
        (image_dir / name).write_bytes(b"fake")

    cfg = ProcessingConfig(
        input_type="image_folder",
        input_path=image_dir,
        output_path=tmp_path / "out",
        model_path=Path("tests/fixtures/model"),
    )

    pages = image_module.collect_ordered_images(config=cfg)

    assert [page.index for page in pages] == [0, 1, 2]
    assert [p.image_path.name for p in pages] == ["page_01.png", "page_02.png", "page_10.png"]

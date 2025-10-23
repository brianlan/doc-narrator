import importlib
from dataclasses import dataclass


@dataclass
class FakePage:
    index: int
    image_path: str


def test_extract_major_text_strips_headers():
    module = importlib.import_module("pipelines.vlm_extraction")
    pages = [FakePage(index=0, image_path="page.png")]

    def fake_extractor(path):
        return "Header\nRunning header\nImportant body text\nFooter"

    transcripts = module.extract_major_text(pages=pages, extractor=fake_extractor)

    assert transcripts[0].index == 0
    assert "Important body text" in transcripts[0].text
    assert "Header" not in transcripts[0].text
    assert transcripts[0].language == "en"


def test_language_resolver_applies_override():
    module = importlib.import_module("pipelines.vlm_extraction")
    pages = [FakePage(index=0, image_path="page.png")]

    def fake_extractor(path):
        return "正文"

    transcripts = module.extract_major_text(
        pages=pages,
        extractor=fake_extractor,
        language_resolver=lambda index, text: "zh" if index == 0 else "en",
    )

    assert transcripts[0].language == "zh"

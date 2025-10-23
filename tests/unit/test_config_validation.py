import pathlib

import pytest

from pydantic import ValidationError


@pytest.fixture
def config_module():
    """
    Import the config schemas lazily so the tests will fail until the
    implementation exists.
    """
    import importlib

    return importlib.import_module("config.schemas")


def test_minimal_pdf_config_uses_defaults(tmp_path, config_module):
    cfg = config_module.ProcessingConfig(
        input_type="pdf",
        input_path="/path/to/manual.pdf",
        output_path="/path/to/output",
    )

    assert cfg.input_type == "pdf"
    assert cfg.model_path == pathlib.Path("/ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8")
    assert cfg.dpi == 300
    assert cfg.audio_split_seconds == 600
    assert cfg.max_retries == 3
    assert cfg.batch_size == 4
    assert cfg.gpu_device == "cuda:0"
    assert cfg.language_overrides == {}


def test_image_folder_config_accepts_language_overrides(config_module):
    cfg = config_module.ProcessingConfig(
        input_type="image_folder",
        input_path="/data/pages",
        output_path="/tmp/audio",
        language_overrides={"1-3": "zh"},
        voice_overrides={"EN": "en-custom"},
        audio_split_seconds=900,
        max_retries=5,
        batch_size=2,
        dpi=200,
        gpu_device="cuda:1",
    )

    assert cfg.input_type == "image_folder"
    assert cfg.language_overrides == {"1-3": "zh"}
    assert cfg.voice_overrides == {"en": "en-custom"}
    assert cfg.audio_split_seconds == 900
    assert cfg.max_retries == 5
    assert cfg.batch_size == 2
    assert cfg.dpi == 200
    assert cfg.gpu_device == "cuda:1"


@pytest.mark.parametrize(
    "overrides",
    [
        {"start-end": "en"},
        {"-1": "en"},
        {"2-1": "en"},
        {"0": "english"},
    ],
)
def test_language_overrides_validate_ranges(overrides, config_module):
    with pytest.raises(ValidationError):
        config_module.ProcessingConfig(
            input_type="pdf",
            input_path="/tmp/doc.pdf",
            output_path="/tmp/out",
            language_overrides=overrides,
        )


@pytest.mark.parametrize(
    "voice_overrides",
    [
        {"en": ""},
        {"english": "voice"},
    ],
)
def test_voice_overrides_validate(voice_overrides, config_module):
    with pytest.raises(ValidationError):
        config_module.ProcessingConfig(
            input_type="pdf",
            input_path="/tmp/doc.pdf",
            output_path="/tmp/out",
            voice_overrides=voice_overrides,
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("audio_split_seconds", 0),
        ("audio_split_seconds", -1),
        ("max_retries", 0),
        ("batch_size", 0),
        ("dpi", 0),
    ],
)
def test_numeric_fields_must_be_positive(field, value, config_module):
    valid_kwargs = dict(
        input_type="pdf",
        input_path="/some/input.pdf",
        output_path="/out",
    )
    valid_kwargs[field] = value

    with pytest.raises(ValidationError):
        config_module.ProcessingConfig(**valid_kwargs)


def test_input_type_must_be_supported(config_module):
    with pytest.raises(ValidationError):
        config_module.ProcessingConfig(
            input_type="word",
            input_path="/tmp/doc.docx",
            output_path="/tmp/out",
        )

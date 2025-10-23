"""
Pydantic configuration schemas for Doc Narrator runtime.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Literal, Optional

from pydantic import BaseModel, Field, field_validator


DEFAULT_MODEL_PATH = Path("/ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8")
SUPPORTED_INPUT_TYPES = {"pdf", "image_folder"}


class ProcessingConfig(BaseModel):
    input_type: Literal["pdf", "image_folder"]
    input_path: Path
    output_path: Path
    model_path: Path = Field(default=DEFAULT_MODEL_PATH)
    dpi: int = 300
    language_overrides: Dict[str, str] = Field(default_factory=dict)
    voice_overrides: Dict[str, str] = Field(default_factory=dict)
    audio_split_seconds: int = 600
    max_retries: int = 3
    batch_size: int = 4
    gpu_device: str = "cuda:0"

    model_config = {
        "use_enum_values": True,
        "validate_assignment": True,
    }

    @field_validator("input_type")
    @classmethod
    def _validate_input_type(cls, value: str) -> str:
        if value not in SUPPORTED_INPUT_TYPES:
            raise ValueError(
                f"input_type must be one of {sorted(SUPPORTED_INPUT_TYPES)}, got {value!r}"
            )
        return value

    @field_validator(
        "audio_split_seconds", "max_retries", "batch_size", "dpi", mode="after"
    )
    @classmethod
    def _ensure_positive(cls, value: int, field) -> int:
        if value < 1:
            raise ValueError(f"{field.field_name} must be positive")
        return value

    @field_validator("model_path", "input_path", "output_path")
    @classmethod
    def _expand_paths(cls, value: Path) -> Path:
        return value

    @field_validator("language_overrides", mode="after")
    @classmethod
    def _validate_language_overrides(cls, value: Dict[str, str]) -> Dict[str, str]:
        normalized: Dict[str, str] = {}
        pattern = re.compile(r"^[a-z]{2}$", re.IGNORECASE)
        for key, language in value.items():
            language = (language or "").strip()
            if not pattern.match(language):
                raise ValueError(f"Invalid language code '{language}' for override '{key}'")
            if "-" in key:
                start_str, end_str = key.split("-", 1)
            else:
                start_str = end_str = key
            try:
                start = int(start_str)
                end = int(end_str)
            except ValueError as exc:
                raise ValueError(f"Language override key '{key}' must be an integer or range") from exc
            if start < 0 or end < 0 or end < start:
                raise ValueError(f"Language override '{key}' must define a non-negative ascending range")
            normalized[key] = language.lower()
        return normalized

    @field_validator("voice_overrides", mode="after")
    @classmethod
    def _validate_voice_overrides(cls, value: Dict[str, str]) -> Dict[str, str]:
        pattern = re.compile(r"^[a-z]{2}$", re.IGNORECASE)
        normalized: Dict[str, str] = {}
        for language, voice in value.items():
            language_code = (language or "").strip()
            if not pattern.match(language_code):
                raise ValueError(f"Invalid language code '{language}' in voice_overrides")
            voice_value = (voice or "").strip()
            if not voice_value:
                raise ValueError(f"Voice override for language '{language}' cannot be empty")
            normalized[language_code.lower()] = voice_value
        return normalized


__all__ = ["ProcessingConfig", "DEFAULT_MODEL_PATH", "SUPPORTED_INPUT_TYPES"]

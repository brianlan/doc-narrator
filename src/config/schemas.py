"""
Pydantic configuration schemas for Doc Narrator runtime.
"""

from __future__ import annotations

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


__all__ = ["ProcessingConfig", "DEFAULT_MODEL_PATH", "SUPPORTED_INPUT_TYPES"]

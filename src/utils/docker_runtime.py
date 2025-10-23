"""Utilities for verifying GPU runtime prerequisites inside Docker."""

from __future__ import annotations

import os
import subprocess


def ensure_visible_devices() -> None:
    """Ensure CUDA devices are exposed to the container."""
    value = os.environ.get("CUDA_VISIBLE_DEVICES")
    if value is not None and value.strip() == "":
        raise RuntimeError("CUDA_VISIBLE_DEVICES is empty; no GPUs are accessible.")


def ensure_gpu_runtime() -> None:
    """Run ``nvidia-smi`` to confirm the driver stack is available."""
    ensure_visible_devices()
    try:
        subprocess.run(
            ["nvidia-smi", "-L"],
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as exc:  # pragma: no cover - subprocess path
        raise RuntimeError("Unable to query GPU runtime") from exc


__all__ = ["ensure_visible_devices", "ensure_gpu_runtime"]

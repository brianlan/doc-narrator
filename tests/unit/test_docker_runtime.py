import subprocess

import pytest


@pytest.fixture
def runtime_module():
    import importlib

    return importlib.import_module("utils.docker_runtime")


def test_check_gpu_available_invokes_nvidia_smi(monkeypatch, runtime_module):
    calls = []

    def fake_run(cmd, capture_output, text, check):
        calls.append(cmd)
        class Result:
            returncode = 0
            stdout = "GPU 0"
        return Result()

    monkeypatch.setattr(subprocess, "run", fake_run)

    runtime_module.ensure_gpu_runtime()

    assert calls and calls[0][:2] == ["nvidia-smi", "-L"]


def test_check_gpu_available_raises_on_failure(monkeypatch, runtime_module):
    def fake_run(cmd, capture_output, text, check):
        raise subprocess.CalledProcessError(1, cmd, "", "command failed")

    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(RuntimeError):
        runtime_module.ensure_gpu_runtime()


def test_validate_cuda_visible_devices(monkeypatch, runtime_module):
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "")

    with pytest.raises(RuntimeError):
        runtime_module.ensure_visible_devices()

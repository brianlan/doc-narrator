"""GPU benchmark harness for Doc Narrator pipeline throughput.

This script exercises the narration pipeline end-to-end using a sample
configuration and records throughput/latency metrics. The intent is to
integrate this module with ``pytest-benchmark`` or a custom driver so that
regressions in PDF ingest, VLM extraction, or TTS synthesis are caught early.

Usage (standalone):

.. code-block:: bash

    python scripts/benchmarks/narration_benchmark.py --config config/narration.yaml

On success, the script prints a JSON payload with timing information that can
be parsed by CI systems.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Dict

from checkpoints.manager import CheckpointManager
from cli.main import execute_pipeline, generate_job_id, _load_config, _ensure_model_path
from config.schemas import ProcessingConfig


def _run_benchmark(cfg: ProcessingConfig) -> Dict[str, Any]:
    job_id = generate_job_id()
    _ensure_model_path(cfg)
    checkpoint_path = cfg.output_path / "checkpoints.db"
    checkpoint_manager = CheckpointManager(checkpoint_path)

    start = time.perf_counter()
    execute_pipeline(cfg, job_id=job_id, resume=False, checkpoint_manager=checkpoint_manager)
    elapsed = time.perf_counter() - start

    page_count = checkpoint_manager.get_state(job_id).total_pages
    throughput = page_count / elapsed if elapsed else 0.0

    return {
        "job_id": job_id,
        "pages": page_count,
        "elapsed_seconds": elapsed,
        "pages_per_second": throughput,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Doc Narrator GPU benchmark")
    parser.add_argument("--config", required=True, type=Path, help="Path to narration config YAML")
    parser.add_argument("--output", type=Path, help="Optional path to write JSON metrics")
    args = parser.parse_args()

    cfg = _load_config(args.config)
    metrics = _run_benchmark(cfg)
    payload = json.dumps(metrics, indent=2)
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()

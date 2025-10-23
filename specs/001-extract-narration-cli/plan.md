# Implementation Plan: Doc Narrator CLI Automation

**Branch**: `001-extract-narration-cli` | **Date**: 2025-10-22 | **Spec**: [/home/rlan/projects/doc-narrator/specs/001-extract-narration-cli/spec.md](/home/rlan/projects/doc-narrator/specs/001-extract-narration-cli/spec.md)
**Input**: Feature specification from `/specs/001-extract-narration-cli/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Deliver a Dockerized Python CLI that converts PDFs or ordered image folders into narrated audio by converting PDFs to page images, extracting major text via the local Qwen3 vision-language model, and synthesizing bilingual audio with checkpointing to resume long jobs. The workflow is fully driven by a validated configuration file, emits structured transcripts and audio segments, and enforces the constitution’s TDD-first, automation, UX consistency, and performance guardrail mandates.

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: Python 3.11  
**Primary Dependencies**: Typer for CLI orchestration, Pydantic for configuration validation, pdf2image & Pillow for PDF rendering, PyTorch + ModelScope runtime for Qwen3 VLM invocation, EdgeTTS for bilingual speech synthesis (configurable via `voice_overrides`), rich for logging.  
**Storage**: Local filesystem directories for inputs, intermediary artifacts, checkpoints, and outputs.  
**Testing**: pytest with pytest-benchmark for performance assertions, plus golden transcript/audio fixtures for integration tests.  
**Target Platform**: Linux hosts with NVIDIA GPUs accessible inside Docker (CUDA 12) and offline access to `/ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8`.  
**Project Type**: Single CLI project under `src/` with modular services and shared libraries.  
**Performance Goals**: ≥15 PDF pages/minute for extraction pipeline; ≤10 seconds audio synthesis per 1,000 characters; <2% unwanted layout content in transcripts.  
**Constraints**: Must run entirely offline, respect GPU VRAM limits, split audio when duration exceeds config thresholds, and ensure resumable checkpoints survive container restarts.  
**Scale/Scope**: Designed for documents up to 500 pages (~250k characters) with concurrent single-job execution; future multi-job scheduling out of scope.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- ✅ TDD-First: Commit to writing failing tests for PDF-to-image ordering, VLM exclusion rules, checkpoint resume integrity, and TTS splitting before implementation; capture them in `tests/integration/` and `tests/unit/`.
- ✅ Automation: Extend CI to run unit, integration, regression, static, and benchmark checks for the CLI; add smoke-run scripts that execute against sample PDFs/images (including bilingual fixtures) to guard against regressions.
- ✅ UX Consistency: Update CLI usage docs, quickstart, and help output to mirror constitution expectations; ensure error messaging and summaries follow Doc Narrator style guidelines.
- ✅ Performance Guardrails: Bake page throughput and audio latency assertions into automated benchmarks; monitor GPU memory budgets with profiling hooks surfaced in test logs.
- ✅ Rationale Documentation: No waivers requested; all constraints align with constitution mandates.

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
src/
├── cli/
│   └── main.py
├── config/
│   └── schemas.py
├── pipelines/
│   ├── pdf_ingest.py
│   ├── image_ingest.py
│   ├── vlm_extraction.py
│   └── tts_synthesis.py
├── checkpoints/
│   └── manager.py
└── utils/
    ├── logging.py
    ├── docker_runtime.py
    └── output_packager.py

tests/
├── unit/
│   ├── test_config_validation.py
│   ├── test_pdf_ingest.py
│   ├── test_image_ingest.py
│   ├── test_vlm_extraction.py
│   ├── test_tts_synthesis.py
│   ├── test_checkpoint_manager.py
│   ├── test_logging.py
│   ├── test_docker_runtime.py
│   └── test_orchestrator.py
├── integration/
│   ├── test_full_pdf_flow.py
│   ├── test_resume_flow.py
│   └── test_bilingual_audio.py
└── contract/
    └── test_cli_contract.py
```

**Structure Decision**: Single CLI project rooted in `src/` with pipeline modules for ingest, extraction, TTS, and checkpoint management; dedicated `tests/` hierarchy mirrors module responsibilities and supports contract/regression coverage.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
No constitution violations anticipated; table remains unused.

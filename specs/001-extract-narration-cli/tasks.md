# Tasks: Doc Narrator CLI Automation

**Input**: Design documents from `/specs/001-extract-narration-cli/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Automated tests are MANDATORY. Document them ahead of implementation tasks and execute them (failing first) before writing feature code in line with the TDD-first constitution.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Add Typer, Pydantic, pdf2image, Pillow, torch, modelscope, edge-tts, rich, pytest, and pytest-benchmark dependencies in `pyproject.toml`
- [ ] T002 Create package scaffold with empty initializers in `src/__init__.py`
- [ ] T003 Author GPU-enabled base image recipe in `docker/Dockerfile`
- [ ] T004 Publish editable sample configuration template in `config/narration.example.yaml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 [P] Write configuration schema validation tests covering required fields and defaults in `tests/unit/test_config_validation.py`
- [ ] T006 Implement `ProcessingConfig` Pydantic models and load helpers in `src/config/schemas.py`
- [ ] T007 [P] Write CLI command contract tests for `narrate` subcommands in `tests/contract/test_cli_contract.py`
- [ ] T008 Implement Typer CLI scaffold with `run`, `resume`, `validate`, and `clean` entrypoints in `src/cli/main.py`
- [ ] T009 [P] Author checkpoint persistence unit tests for SQLite-backed storage in `tests/unit/test_checkpoint_manager.py`
- [ ] T010 Implement SQLite checkpoint manager with CRUD operations in `src/checkpoints/manager.py`
- [ ] T011 [P] Write structured logging unit tests for contextual metadata emission in `tests/unit/test_logging.py`
- [ ] T012 Implement Rich-based logging utilities for CLI feedback in `src/utils/logging.py`
- [ ] T013 [P] Write Docker runtime helper tests for GPU availability detection in `tests/unit/test_docker_runtime.py`
- [ ] T014 Implement Docker runtime helper for environment probes in `src/utils/docker_runtime.py`
- [ ] T015 [P] Write pipeline orchestrator stub tests asserting stage sequencing hooks in `tests/unit/test_orchestrator.py`
- [ ] T016 Implement pipeline orchestrator skeleton coordinating ingest/extract/tts stages in `src/pipelines/orchestrator.py`
- [ ] T017 [P] Author fail-fast resource validation tests for missing model/config paths in `tests/unit/test_cli_contract.py`
- [ ] T018 Implement fail-fast resource validation in Typer commands within `src/cli/main.py`

---

## Phase 3: User Story 1 - Convert Technical PDF to Audio Narration (Priority: P1) 🎯 MVP

**Goal**: Produce narrated audio from a PDF while excluding non-major layout content.

**Independent Test**: Execute `narrate run` on a multi-page technical PDF and verify audio segments retain only body text in correct order.

### Tests for User Story 1 (MANDATORY - execute before implementation) ⚠️

- [ ] T019 [P] [US1] Create end-to-end failing integration test for PDF/image-to-audio flow in `tests/integration/test_full_pdf_flow.py`
- [ ] T020 [P] [US1] Add pdf-to-image ordering unit tests in `tests/unit/test_pdf_ingest.py`
- [ ] T021 [P] [US1] Add image-folder ingestion unit tests ensuring ordering in `tests/unit/test_image_ingest.py`
- [ ] T022 [P] [US1] Add VLM filtering rules unit tests in `tests/unit/test_vlm_extraction.py`
- [ ] T023 [P] [US1] Add audio splitting threshold unit tests in `tests/unit/test_tts_synthesis.py`

### Implementation for User Story 1

- [ ] T024 [US1] Implement PDF ingestion pipeline with ordering and orientation handling in `src/pipelines/pdf_ingest.py`
- [ ] T025 [US1] Implement image-folder ingestion pipeline preserving supplied order in `src/pipelines/image_ingest.py`
- [ ] T026 [US1] Implement VLM extraction pipeline enforcing exclusion of headers/footers in `src/pipelines/vlm_extraction.py`
- [ ] T027 [US1] Implement TTS synthesis pipeline with duration-based splitting in `src/pipelines/tts_synthesis.py`
- [ ] T028 [US1] Persist transcripts and metadata bundle in `src/utils/output_packager.py`
- [ ] T029 [US1] Orchestrate ingest→extract→synthesize flow in `src/pipelines/orchestrator.py`
- [ ] T030 [US1] Wire `narrate run` command to orchestrator outputs in `src/cli/main.py`

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently.

---

## Phase 4: User Story 2 - Resume Long-Running Conversion (Priority: P1)

**Goal**: Resume interrupted narration jobs without reprocessing completed pages.

**Independent Test**: Interrupt a run mid-execution, invoke `narrate resume`, and confirm processing continues from the next pending page with identical outputs.

### Tests for User Story 2 (MANDATORY - execute before implementation) ⚠️

- [ ] T031 [P] [US2] Add resume flow integration test covering interruption recovery in `tests/integration/test_resume_flow.py`
- [ ] T032 [P] [US2] Add checkpoint resume unit tests ensuring page skips in `tests/unit/test_checkpoint_manager.py`
- [ ] T033 [P] [US2] Add retry exhaustion unit tests for VLM failures in `tests/unit/test_orchestrator.py`
- [ ] T034 [P] [US2] Add failure-handling integration test covering retry cap in `tests/integration/test_full_pdf_flow.py`

### Implementation for User Story 2

- [ ] T035 [US2] Persist job state transitions and partial outputs in `src/checkpoints/manager.py`
- [ ] T036 [US2] Enhance orchestrator to skip completed pages using checkpoints and enforce retry caps in `src/pipelines/orchestrator.py`
- [ ] T037 [US2] Implement `narrate resume` and `narrate validate` flows in `src/cli/main.py`
- [ ] T038 [US2] Emit resume progress logging with recovery summaries in `src/utils/logging.py`

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently.

---

## Phase 5: User Story 3 - Bilingual Content Narration (Priority: P2)

**Goal**: Deliver bilingual narration that respects language-specific pronunciation and overrides.

**Independent Test**: Run `narrate run` on a bilingual document with overrides and confirm language-specific voices and metadata.

### Tests for User Story 3 (MANDATORY - execute before implementation) ⚠️

- [ ] T039 [P] [US3] Add bilingual audio integration test validating pronunciation in `tests/integration/test_bilingual_audio.py`
- [ ] T040 [P] [US3] Add language override unit tests in `tests/unit/test_tts_synthesis.py`

### Implementation for User Story 3

- [ ] T041 [US3] Implement voice selection and language detection in `src/pipelines/tts_synthesis.py`
- [ ] T042 [US3] Propagate per-page language metadata into transcripts in `src/pipelines/vlm_extraction.py`
- [ ] T043 [US3] Validate language_override ranges in `src/config/schemas.py`

**Checkpoint**: All user stories should now be independently functional.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T044 Update quickstart instructions with final CLI commands in `specs/001-extract-narration-cli/quickstart.md`
- [ ] T045 Add GPU benchmark harness covering throughput budgets in `scripts/benchmarks/narration_benchmark.py`
- [ ] T046 Create smoke-run script for end-to-end validation in `scripts/smoke/run_doc_narrator_cli.sh`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Complete before foundational work begins.
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational completion; forms MVP.
- **User Story 2 (Phase 4)**: Depends on User Story 1 artifacts (checkpoints emitted) and Foundational layers.
- **User Story 3 (Phase 5)**: Depends on User Story 1 (transcripts/audio pipeline) and Foundational config schema.
- **Polish (Final Phase)**: Depends on all story phases finishing successfully.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after foundational completion—no other story dependencies.
- **User Story 2 (P1)**: Requires User Story 1 pipelines to persist checkpoints; runs after US1.
- **User Story 3 (P2)**: Requires User Story 1 pipelines for base narration and US2 checkpoint enhancements for language metadata integrity.

### Within Each User Story

- Tests MUST be written and FAIL before implementation.
- Implement shared pipeline modules before CLI wiring within the same story.
- Ensure transcripts/audio artifacts are generated before logging or packaging enhancements.
- Complete story-specific documentation updates before moving to the next priority.

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel (none marked here).
- Foundational tests (T005, T007, T009, T011, T013, T015, T017) may run concurrently before their paired implementations.
- User Story 1 testing tasks (T019–T023) can run in parallel; implementation tasks T024–T030 can run in parallel once their respective tests exist.
- User Story 2 test tasks T031–T034 can run in parallel; implementation tasks T035–T038 can be split across developers.
- User Story 3 test tasks T039–T040 are parallelizable; implementation tasks T041–T043 have partial independence (T041 and T042 in parallel after T039–T040, T043 can proceed once config schema tests cover override validation).

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
pytest tests/integration/test_full_pdf_flow.py tests/unit/test_pdf_ingest.py tests/unit/test_image_ingest.py tests/unit/test_vlm_extraction.py tests/unit/test_tts_synthesis.py

# Launch all models for User Story 1 together:
python -m src.pipelines.pdf_ingest
python -m src.pipelines.image_ingest
python -m src.pipelines.vlm_extraction
python -m src.pipelines.tts_synthesis
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories).
3. Complete Phase 3: User Story 1 to deliver narrated audio without resume/bilingual features.
4. **STOP and VALIDATE**: Run full integration tests and quickstart smoke to confirm MVP readiness.
5. Deploy/demo MVP to stakeholders for feedback.

### Incremental Delivery

1. Deliver MVP (User Story 1) including automated tests and documentation.
2. Add resume capability (User Story 2) with checkpoint resilience; rerun regression suite.
3. Extend with bilingual narration (User Story 3) and update documentation.
4. Finish polish tasks: quickstart updates, benchmarks, smoke scripts.

### Parallel Team Strategy

1. Assign foundational modules (config, checkpoints, logging, docker helpers) across team members using [P] tasks.
2. After Phase 2 completes, split User Story 1 tasks: one engineer on ingestion/VLM, another on TTS/output packaging, a third on CLI integration.
3. Post-MVP, run User Story 2 and User Story 3 in parallel provided they coordinate on shared files (`src/cli/main.py`, `src/pipelines/orchestrator.py`, `src/config/schemas.py`) via feature branches or paired programming.
4. Reserve time for combined regression run before polishing to ensure cross-story compatibility.

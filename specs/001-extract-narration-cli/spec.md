# Feature Specification: Doc Narrator CLI Automation

**Feature Branch**: `001-extract-narration-cli`  
**Created**: 2025-10-22  
**Status**: Draft  
**Input**: User description: "Build a command line tool, implemented in Python, that takes as input either an image folder or a PDF file and extract the main part of the text and finally use TTS library / model to convert it into audio. The input document should be pre-processed into a series of ordered images if the input is a whole PDF file. Create an isolated environment using docker, and later run the program in the docker. After the images are prepared, call a local VLM (located in /ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8, online documents: https://modelscope.cn/models/Qwen/Qwen3-VL-8B-Instruct-FP8) to extract the major text part content from each image. Normally, page numbers, running header and footer, section dividers and decorative elements, marginal comments, figures, tables, diagrams and epigraphs are considered non-major text content. After all the major text content are extracted for every page, the program continues to convert them into audio using TTS tools / libraries. If the text content is too large, the audio can be separated into parts. This tools should be fully configured through a config file (consider using pydantic). Since, the processing can take a long time, so checkpointing mechanism should be helpful if we want to restore the progress. Supporting Chinese and English is suffice for now."

**Constitution Alignment**:
- Draft failing automated tests first for: PDF ingestion to image conversion, VLM text extraction fidelity, checkpoint resume behaviour, and TTS audio assembly; enforce them in both local runs and CI.
- Update CLI quickstart and operational runbooks to reflect Docker execution, configuration parameters, checkpoint usage, and bilingual narration workflows.
- Establish performance budgets for page throughput, extraction accuracy, and audio generation latency; validate via automated regression and smoke suites triggered on every commit and pull request.
- Record any deviations from Core Principles (e.g., temporary TTS constraints) directly in spec/plan with justification prior to implementation.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Convert Technical PDF to Audio Narration (Priority: P1)

A knowledge worker submits a technical PDF manual and receives clean narrated audio that excludes non-essential layout elements.

**Why this priority**: Delivers the primary value proposition—turning lengthy documents into accessible audio for focused listening.

**Independent Test**: Process a representative multi-page PDF and verify the resulting audio captures only main body text while matching the original order.

**Acceptance Scenarios**:

1. **Given** a PDF uploaded via the CLI, **When** the run completes, **Then** each page's main text is extracted in order and merged into audio segments ready for playback.
2. **Given** pages containing headers, footers, tables, or figures, **When** extraction runs, **Then** the excluded elements do not appear in the audio transcript.

---

### User Story 2 - Resume Long-Running Conversion (Priority: P1)

An operations specialist restarts a previously interrupted narration job and continues from the last completed checkpoint without reprocessing finished pages.

**Why this priority**: Prevents wasted processing time on long documents and ensures resilience against interruptions.

**Independent Test**: Interrupt a conversion mid-way, restart it, and confirm the workflow resumes using stored checkpoints with matching outputs.

**Acceptance Scenario**:

1. **Given** a job with checkpoints saved after each page, **When** the CLI resumes, **Then** it skips completed pages, continues from the next pending page, and produces identical final outputs to an uninterrupted run.

---

### User Story 3 - Bilingual Content Narration (Priority: P2)

A product manager processes a bilingual presentation containing English and Chinese pages and obtains audio narration that preserves language-specific pronunciation.

**Why this priority**: Ensures the tool addresses the stated language support and provides inclusive accessibility.

**Independent Test**: Submit a mixed-language image set and confirm extracted transcripts and audio pronounce and segment both languages correctly.

**Acceptance Scenario**:

1. **Given** input pages alternating between Chinese and English, **When** the job finishes, **Then** transcripts retain original language text and resulting audio uses appropriate voices or pronunciation rules per language.

---

### Edge Cases

- Input PDF contains scanned images with skewed orientation or low resolution requiring fallback messaging.
- Image folder mixes supported and unsupported file formats.
- Local VLM path is unreachable or model files are missing.
- TTS synthesis exceeds maximum duration for a single file.
- Configured Docker resources (CPU/GPU/memory) are insufficient for model inference.
- A page repeatedly fails VLM extraction after retries, requiring operator investigation before re-run.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The CLI MUST accept either a single PDF file or a directory of ordered images as the primary input.
- **FR-002**: The workflow MUST convert each PDF page into sequentially numbered images while preserving original order and orientation metadata.
- **FR-003**: The system MUST read processing parameters (paths, batching, language preferences, output targets, timeout thresholds) from a validated configuration file supplied at runtime.
- **FR-004**: The CLI MUST execute inside an isolated Docker environment with all dependencies bundled, and provide commands to build and run the containerized workflow.
- **FR-005**: The solution MUST interface with the organization’s local vision-language model stored at `/ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8` to extract major body text from each page image.
- **FR-006**: The extraction step MUST exclude non-major content (headers, footers, marginalia, figures, tables, diagrams, decorative elements) and capture only narrative body text in reading order.
- **FR-007**: The workflow MUST store per-page transcripts alongside metadata (page index, language, confidence score) for downstream validation.
- **FR-008**: The TTS stage MUST transform extracted text into audio files, splitting content into sequential parts whenever duration or file-size thresholds defined in configuration are exceeded.
- **FR-009**: The system MUST retain support for both Chinese and English narration, selecting appropriate voices or pronunciation rules automatically based on detected language cues.
- **FR-010**: The workflow MUST implement checkpointing that records completed stages (image conversion, text extraction, audio generation) and supports resuming from the last successful checkpoint without duplicating work.
- **FR-011**: The CLI MUST emit progress logs and summaries indicating processed pages, skipped elements, errors, and final artifact locations.
- **FR-012**: Upon completion, the system MUST deliver organized outputs (transcripts, audio segments, metadata) in a structured directory or packaged archive defined by configuration.
- **FR-013**: The process MUST fail fast with actionable error messages when required resources (model path, output directory, configuration fields) are missing or invalid.
- **FR-014**: The solution MUST provide verification hooks (e.g., dry-run or validation command) that check configuration and environment readiness before full processing begins.
- **FR-015**: When the vision-language model fails to extract text for a page, the workflow MUST retry a capped number of times and terminate the job with a clear error if the page remains unprocessed, preventing distribution of incomplete audio.

### Key Entities *(include if feature involves data)*

- **ProcessingConfig**: Structured representation of all runtime parameters, including input source, model path, batching rules, language handling, and output destinations.
- **ProcessingJob**: Logical unit representing a single execution request, tracking status, timestamps, progress metrics, and generated artifacts.
- **PageArtifact**: Bundle for each page containing source image reference, extracted text transcript, language/quality metadata, and resulting audio segment references.
- **CheckpointRecord**: Persistent record documenting the latest completed step per page and global progress to enable resumable execution.

## Performance & Automation Guardrails *(mandatory)*

- **Performance Budgets**: Process at least 15 PDF pages per minute for image conversion and text extraction on reference hardware; produce audio within 10 seconds per 1,000 characters; maintain extraction accuracy such that less than 2% of excluded elements appear in transcripts.
- **Test Enforcement**: Automated regression suite MUST cover PDF-to-image ordering, exclusion of non-major content, checkpoint resume integrity, bilingual audio generation, and performance budget thresholds via measurable assertions.
- **CI Coverage**: CI pipeline MUST run unit tests, integration workflows against sample documents, configuration validation checks, and lint/static analysis on every commit and pull request.
- **Documentation Updates**: Update CLI usage guide, Docker runbook, and troubleshooting FAQ with configuration schema, checkpoint instructions, bilingual considerations, and performance expectations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of pilot users complete document-to-audio conversion without manual intervention, as measured during acceptance testing.
- **SC-002**: Average time from job start to first audio output is under 5 minutes for a 100-page mixed-language document.
- **SC-003**: User feedback surveys report at least 4.5/5 satisfaction for audio clarity and content relevance across both supported languages.
- **SC-004**: Resume operations recover from simulated interruptions with zero duplicated processing and no more than 2 minutes of additional runtime overhead.

## Assumptions & Dependencies

- Existing infrastructure provides GPU-enabled hosts capable of running the local Qwen vision-language model within Docker.
- Approved TTS engines already support Chinese and English output with appropriate pronunciation controls.
- Users have permissions to mount the `/ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8` directory inside the container.
- Source documents are legally cleared for processing and comply with organizational data-handling policies.

## Clarifications

### Session 2025-10-22

- Q: How should the workflow respond when the vision-language model cannot extract text for a page after initial attempts? → A: Retry a limited number of times and fail the job if extraction still fails.

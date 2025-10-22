# Doc Narrator CLI Automation – Research Notes

## Decision 1: Python 3.11 with Typer CLI scaffold
- **Decision**: Use Python 3.11 and Typer to implement the command line workflow.
- **Rationale**: Aligns with existing Python-based tooling, provides strong typing and async support, and Typer offers intuitive CLI ergonomics while keeping dependencies lightweight.
- **Alternatives considered**:
  - **Click**: Mature but less type-friendly; Typer builds on Click with better developer experience.
  - **Rust CLI (e.g., Clap)**: Higher performance but would conflict with constitution KISS/YAGNI for the current Python-centric ecosystem.

## Decision 2: pdf2image + Pillow for PDF rasterization
- **Decision**: Render PDF pages to images using pdf2image with poppler utilities and Pillow for post-processing.
- **Rationale**: Reliable conversion with control over DPI, rotation, and output format; integrates smoothly into Docker and works offline.
- **Alternatives considered**:
  - **PyMuPDF (fitz)**: Direct text extraction but less precise for layout-heavy or scanned PDFs; we need consistent images for the VLM.
  - **Ghostscript CLI**: Powerful yet adds external dependency complexity without additional benefit.

## Decision 3: Local Qwen3 VLM via ModelScope runtime
- **Decision**: Invoke `/ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8` through ModelScope and PyTorch with GPU acceleration.
- **Rationale**: Meets offline requirement, leverages existing optimized checkpoint, and allows batching plus retry control.
- **Alternatives considered**:
  - **Remote API (OpenAI/Azure)**: Violates offline constraint and introduces latency and data governance concerns.
  - **OCR-only (Tesseract)**: Cannot match semantic understanding needed to exclude layout artifacts.

## Decision 4: EdgeTTS-compatible synthesis with segmentation
- **Decision**: Use a modular TTS interface supporting both EdgeTTS (for English) and a Chinese-capable voice (e.g., Azure Neural offline voice pack or Coqui TTS model) abstracted behind a common adapter.
- **Rationale**: Provides high-quality pronunciation for both languages and allows future swap-outs without touching pipeline logic.
- **Alternatives considered**:
  - **Single bilingual TTS model**: Fewer moving parts but risk of lower quality for one language.
  - **External SaaS TTS**: Conflicts with offline requirement and data governance controls.

## Decision 5: Checkpointing via SQLite-backed state store
- **Decision**: Track per-page status, transcripts, and audio references in a lightweight SQLite database stored alongside output artifacts.
- **Rationale**: ACID semantics ensure recovery after interruptions, easy to query for resume logic, and SQLite runs inside Docker without extra services.
- **Alternatives considered**:
  - **JSON files per page**: Simple but fragile under concurrent writes and harder to resume accurately.
  - **Redis or external DB**: Adds operational overhead not justified for single-job processing.

## Decision 6: Testing and automation strategy
- **Decision**: Adopt pytest with golden fixtures, GPU-aware integration smoke tests, and benchmark assertions tied to performance budgets.
- **Rationale**: Satisfies TDD-first mandate, keeps CI automation aligned, and ensures measurable guardrail enforcement.
- **Alternatives considered**:
  - **Nose/behave**: Less maintained or too heavy for primary testing; pytest ecosystem already standard.
  - **Manual QA scripts**: Would violate constitution requirements for automated checks.

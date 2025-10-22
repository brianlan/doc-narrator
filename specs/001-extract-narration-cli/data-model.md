# Data Model – Doc Narrator CLI Automation

## ProcessingConfig
- **Fields**:
  - `input_type` (enum: `pdf`, `image_folder`)
  - `input_path` (string, absolute path)
  - `output_path` (string, absolute path)
  - `model_path` (string, default `/ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8`)
  - `dpi` (integer, default 300)
  - `language_overrides` (map<page_range, language_code>)
  - `audio_split_seconds` (integer, default 600)
  - `max_retries` (integer, default 3)
  - `batch_size` (integer, default 4 pages)
  - `gpu_device` (string, default `cuda:0`)
- **Relationships**: Owned by ProcessingJob at initialization.
- **Validation**: Paths must exist or be creatable; `audio_split_seconds` > 0; `max_retries` ≥ 1; language codes follow ISO 639-1.

## ProcessingJob
- **Fields**:
  - `job_id` (UUID, primary key)
  - `status` (enum: `pending`, `running`, `paused`, `failed`, `completed`)
  - `started_at` / `updated_at` (timestamps)
  - `total_pages` (integer)
  - `processed_pages` (integer)
  - `config_snapshot` (JSON copy of ProcessingConfig)
- **Relationships**: References multiple PageArtifacts and a single CheckpointRecord.
- **Lifecycle**: Created when CLI run begins; transitions through statuses; reaches terminal state `failed` or `completed`.

## PageArtifact
- **Fields**:
  - `job_id` (UUID, FK to ProcessingJob)
  - `page_index` (integer, primary key with job)
  - `image_path` (string)
  - `transcript_text` (text)
  - `language` (enum: `en`, `zh`)
  - `confidence` (float 0–1)
  - `audio_segments` (array<string>)
  - `status` (enum: `pending`, `image_ready`, `text_extracted`, `audio_generated`, `failed`)
- **Relationships**: Each page can spawn multiple AudioSegments.
- **Validation**: Confidence must be populated when status ≥ `text_extracted`; audio segments list non-empty when `audio_generated`.

## AudioSegment
- **Fields**:
  - `job_id` (UUID, FK)
  - `page_index` (integer)
  - `segment_index` (integer)
  - `file_path` (string)
  - `duration_seconds` (float)
- **Relationships**: Linked to PageArtifact by composite key (job_id, page_index).
- **Validation**: Duration respects `audio_split_seconds`; file exists post-generation.

## CheckpointRecord
- **Fields**:
  - `job_id` (UUID, primary key)
  - `last_completed_stage` (enum: `init`, `images`, `text`, `audio`)
  - `last_processed_page` (integer)
  - `resume_token` (string, optional metadata for resuming)
- **Relationships**: One-to-one with ProcessingJob.
- **Lifecycle**: Updated after each stage completes or retries exhaust.

## LogEvent (supporting observability)
- **Fields**:
  - `job_id` (UUID)
  - `timestamp` (datetime)
  - `level` (enum: `info`, `warning`, `error`)
  - `message` (string)
  - `context` (JSON)
- **Usage**: Provides structured logging feed for troubleshooting and audit trails.

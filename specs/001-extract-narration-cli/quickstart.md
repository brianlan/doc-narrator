# Quickstart – Doc Narrator CLI Automation

## 1. Prerequisites
- NVIDIA GPU-enabled Linux host with Docker and NVIDIA Container Toolkit installed.
- Local access to `/ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8`.
- Sample PDF or image folder for validation.

## 2. Prepare Configuration
Copy the sample config and customize:

```bash
cp config/narration.example.yaml config/narration.yaml
```

Edit `config/narration.yaml`:

```yaml
input_type: pdf
input_path: /data/manuals/robotics.pdf
output_path: /data/outputs/robotics-audio
model_path: /ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8
dpi: 300
language_overrides:
  "10-15": zh
voice_overrides:
  en: en-US-GuyNeural
  zh: zh-CN-XiaoxiaoNeural
audio_split_seconds: 600
max_retries: 3
batch_size: 4
gpu_device: cuda:0
```

`language_overrides` accepts single page indices or inclusive ranges in the
format `start-end`. `voice_overrides` maps ISO-639-1 language codes to specific
EdgeTTS-compatible voices; omit entries to fall back to the default voice map.

## 3. Build Docker Image

```bash
docker build -t doc-narrator-cli -f docker/Dockerfile .
```

## 4. Dry-Run Validation

```bash
docker run --rm \
  -v /data/manuals:/inputs \
  -v /data/outputs:/outputs \
  -v /ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8:/models/qwen \
  doc-narrator-cli \
  narrate validate --config /inputs/config/narration.yaml
```

The command checks model availability, disk permissions, and configuration schema without processing pages.

## 5. Full Narration Run

```bash
docker run --gpus all --rm \
  -v /data/manuals:/inputs \
  -v /data/outputs:/outputs \
  -v /ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8:/models/qwen \
  doc-narrator-cli \
  narrate run --config /inputs/config/narration.yaml
```

Outputs appear in `/data/outputs/robotics-audio/` with transcripts, audio segments, metadata, and checkpoints.

## 6. Resume After Interruption

```bash
docker run --gpus all --rm \
  -v /data/manuals:/inputs \
  -v /data/outputs:/outputs \
  -v /ssd4/models/Qwen/Qwen3-VL-8B-Instruct-FP8:/models/qwen \
  doc-narrator-cli \
  narrate resume --job-id <job-uuid> --checkpoint-db /outputs/robotics-audio/checkpoints.db
```

The CLI reloads checkpoint state, skips completed pages, and continues
processing. If you only have the checkpoint database, provide
`--checkpoint-db` without `--config`; the tool will reconstruct the snapshot
automatically.

## 7. Verification Checklist
- Confirm transcripts exclude headers, footers, and decorative elements.
- Listen to spot-check audio segments in both languages for pronunciation accuracy.
- Review logs in `logs/` and checkpoint database for errors or retried pages.

## 8. Cleanup
- Remove temporary image cache with `narrate clean --job-id <job-uuid>`.
- Archive transcripts and audio bundles per documentation standards.

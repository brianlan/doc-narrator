import dataclasses

import pytest


@dataclasses.dataclass
class FakeStage:
    name: str
    events: list
    result: object

    def process(self, config, pages=None, transcripts=None):
        self.events.append(self.name)
        if self.name == "ingest":
            return self.result
        if self.name == "extract":
            return self.result
        return self.result


class FakeCheckpointManager:
    def __init__(self):
        self.stage_calls = []
        self.page_calls = []

    def mark_stage(self, job_id, stage):
        self.stage_calls.append((job_id, stage))

    def mark_page_complete(self, job_id, page_index, stage):
        self.page_calls.append((job_id, page_index, stage))


def test_orchestrator_runs_stages_in_order():
    import importlib

    orchestrator_mod = importlib.import_module("pipelines.orchestrator")

    events = []
    ingest = FakeStage("ingest", events, ["page-1", "page-2"])
    extract = FakeStage("extract", events, ["t1", "t2"])
    synth = FakeStage("synthesize", events, ["audio-1", "audio-2"])
    checkpoints = FakeCheckpointManager()

    orchestrator = orchestrator_mod.PipelineOrchestrator(
        ingest_stage=ingest,
        extract_stage=extract,
        synthesize_stage=synth,
        checkpoint_manager=checkpoints,
        job_id="job-001",
    )

    result = orchestrator.run({"config": "value"})

    assert events == ["ingest", "extract", "synthesize"]
    assert result.transcripts == ["t1", "t2"]
    assert result.audio_segments == ["audio-1", "audio-2"]
    assert checkpoints.stage_calls[-1] == ("job-001", "audio")


def test_orchestrator_updates_checkpoint_per_page():
    import importlib

    orchestrator_mod = importlib.import_module("pipelines.orchestrator")

    events = []

    class IngestStage(FakeStage):
        def process(self, config, pages=None, transcripts=None):
            super().process(config)
            return ["page-1", "page-2"]

    class ExtractStage(FakeStage):
        def process(self, config, pages=None, transcripts=None):
            transcripts = [f"transcript-{p}" for p in pages]
            self.events.append(self.name)
            return transcripts

    class SynthesizeStage(FakeStage):
        def process(self, config, pages=None, transcripts=None):
            outputs = [f"audio-{t}" for t in transcripts]
            self.events.append(self.name)
            return outputs

    checkpoints = FakeCheckpointManager()

    orchestrator = orchestrator_mod.PipelineOrchestrator(
        ingest_stage=IngestStage("ingest", events, None),
        extract_stage=ExtractStage("extract", events, None),
        synthesize_stage=SynthesizeStage("synthesize", events, None),
        checkpoint_manager=checkpoints,
        job_id="job-002",
    )

    orchestrator.run({"config": "value"})

    assert checkpoints.page_calls == [
        ("job-002", 0, "text"),
        ("job-002", 1, "text"),
        ("job-002", 0, "audio"),
        ("job-002", 1, "audio"),
    ]


def test_orchestrator_raises_after_retry_exhaustion():
    import importlib

    orchestrator_mod = importlib.import_module("pipelines.orchestrator")

    class FailingStage(FakeStage):
        def __init__(self, name, events, fail_count):
            super().__init__(name, events, None)
            self._fail_count = fail_count

        def process(self, config, pages=None, transcripts=None):
            if self._fail_count:
                self._fail_count -= 1
                raise RuntimeError("stage failure")
            return super().process(config, pages, transcripts)

    events = []
    ingest = FakeStage("ingest", events, ["page-1"])
    extract = FailingStage("extract", events, fail_count=3)
    synthesize = FakeStage("synthesize", events, ["audio"])
    checkpoints = FakeCheckpointManager()

    orchestrator = orchestrator_mod.PipelineOrchestrator(
        ingest_stage=ingest,
        extract_stage=extract,
        synthesize_stage=synthesize,
        checkpoint_manager=checkpoints,
        job_id="job-003",
    )

    class Config:
        max_retries = 2

    with pytest.raises(RuntimeError):
        orchestrator.run(Config())


from dataclasses import dataclass
import json

from utils.output_packager import persist_outputs


@dataclass
class FakeTranscript:
    index: int
    text: str
    language: str = "en"


@dataclass
class FakeSegment:
    page_index: int
    segment_index: int
    path: str
    voice: str = "en-US"


def test_persist_outputs_writes_json(tmp_path):
    transcripts = [FakeTranscript(index=0, text="Hello"), FakeTranscript(index=1, text="World")]
    segments = [
        FakeSegment(page_index=0, segment_index=0, path=str(tmp_path / "a.wav")),
        FakeSegment(page_index=1, segment_index=0, path=str(tmp_path / "b.wav")),
    ]

    persist_outputs(transcripts, segments, tmp_path / "out")

    transcript_file = tmp_path / "out" / "transcripts.json"
    segment_file = tmp_path / "out" / "audio_segments.json"

    assert transcript_file.exists()
    assert segment_file.exists()

    transcripts_data = json.loads(transcript_file.read_text())
    segment_data = json.loads(segment_file.read_text())

    assert transcripts_data[0]["text"] == "Hello"
    assert transcripts_data[0]["language"] == "en"
    assert segment_data[1]["path"].endswith("b.wav")
    assert segment_data[1]["voice"] == "en-US"

import importlib


def test_synthesize_audio_splits_long_transcripts(tmp_path):
    module = importlib.import_module("pipelines.tts_synthesis")

    transcripts = [
        module.TranscribedPage(index=0, text="A" * 1200),
        module.TranscribedPage(index=1, text="Short text"),
    ]

    calls = []

    def fake_synthesizer(text, voice):
        calls.append((text, voice))
        return tmp_path / f"segment_{len(calls)}.wav"

    segments = module.synthesize_audio_segments(
        transcripts=transcripts,
        synthesizer=fake_synthesizer,
        split_threshold=600,
        voice="edge-default",
    )

    assert len(calls) == 3
    assert len(segments) == 3
    assert segments[0].page_index == 0
    assert segments[1].page_index == 0
    assert segments[2].page_index == 1

import importlib


def test_synthesize_audio_splits_long_transcripts(tmp_path):
    module = importlib.import_module("pipelines.tts_synthesis")

    transcripts = [
        module.TranscribedPage(index=0, text="A" * 1200, language="en"),
        module.TranscribedPage(index=1, text="Short text", language="en"),
    ]

    calls = []

    def fake_synthesizer(text, voice):
        calls.append((text, voice))
        return tmp_path / f"segment_{len(calls)}.wav"

    segments = module.synthesize_audio_segments(
        transcripts=transcripts,
        synthesizer=fake_synthesizer,
        split_threshold=600,
        voice_resolver=lambda page: "en-US",
    )

    assert len(calls) == 3
    assert len(segments) == 3
    assert segments[0].page_index == 0
    assert segments[1].page_index == 0
    assert segments[2].page_index == 1
    assert all(voice == "en-US" for _, voice in calls)
    assert all(segment.voice == "en-US" for segment in segments)


def test_synthesize_audio_applies_language_override(tmp_path):
    module = importlib.import_module("pipelines.tts_synthesis")

    transcripts = [
        module.TranscribedPage(index=0, text="你好", language="zh"),
        module.TranscribedPage(index=1, text="Hello", language="en"),
    ]

    voices = []

    def fake_synthesizer(text, voice):
        voices.append(voice)
        return tmp_path / f"segment_{len(voices)}.wav"

    segments = module.synthesize_audio_segments(
        transcripts=transcripts,
        synthesizer=fake_synthesizer,
        split_threshold=600,
        voice_resolver=lambda page: "zh-CN" if page.language == "zh" else "en-US",
    )

    assert len(segments) == 2
    assert voices == ["zh-CN", "en-US"]
    assert segments[0].voice == "zh-CN"
    assert segments[1].voice == "en-US"


def test_default_voice_resolver_honors_config_overrides():
    orchestrator = importlib.import_module("pipelines.orchestrator")
    config_module = importlib.import_module("config.schemas")
    tts_module = importlib.import_module("pipelines.tts_synthesis")

    cfg = config_module.ProcessingConfig(
        input_type="pdf",
        input_path="/tmp/manual.pdf",
        output_path="/tmp/output",
        voice_overrides={"zh": "custom-zh-voice"},
    )

    resolver = orchestrator.default_voice_resolver_factory()(cfg)
    zh_page = tts_module.TranscribedPage(index=0, text="你好", language="zh")
    en_page = tts_module.TranscribedPage(index=1, text="Hello", language="en")

    assert resolver(zh_page) == "custom-zh-voice"
    assert resolver(en_page).startswith("en-")

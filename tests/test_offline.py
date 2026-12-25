from types import SimpleNamespace

import pytest

from heyskydive import app, english, speech
from heyskydive.config import Config


@pytest.mark.parametrize("lang", ["en", "ja", "system"])
def test_fallback_requires_missing_sapi(monkeypatch, lang):
    calls = []

    def unavailable(*_):
        raise speech.EnglishRecognizerMissing()

    monkeypatch.setattr(english, "listen", lambda device, *_: calls.append(device))
    monkeypatch.setattr(speech, "listen", lambda *_: None)
    cfg = Config(language=lang, microphone="chosen")
    app.listen(cfg, None, None)
    assert not calls
    monkeypatch.setattr(speech, "listen", unavailable)
    app.listen(cfg, None, None)
    assert calls == ["chosen"]


@pytest.mark.parametrize(
    "score, expected", [(0.7, None), (0.75, -1), (0.85, 0), (0.92, 1)]
)
def test_exact_english_phrase(score, expected):
    result = {"text": "hey skydive", "result": [{"conf": 1.0}, {"conf": score}]}
    assert english.result_score(result) == expected
    for phrase in ("[unk] hey skydive", "hey sky drive", "hey skype", "skydive", ""):
        assert english.result_score(dict(result, text=phrase)) is None


def test_device_identity(monkeypatch):
    monkeypatch.setattr(speech, "devices", lambda: {"chosen": "USB"})
    devices = [{"max_input_channels": 1, "name": "USB", "hostapi": 0}]
    audio = SimpleNamespace(
        query_devices=lambda: devices, query_hostapis=lambda _: {"name": "MME"}
    )
    assert english.input_index("", audio) is None
    assert english.input_index("chosen", audio) == 0
    with pytest.raises(OSError):
        english.input_index("gone", audio)
    devices.append(devices[0])
    with pytest.raises(OSError):
        english.input_index("chosen", audio)

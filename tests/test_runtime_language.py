"""Settings and wake language must remain independent."""

import threading
from types import SimpleNamespace

import pytest

from heyskydive import app, english, speech
from heyskydive.config import Config
from heyskydive.i18n import current_language, set_language, t


@pytest.fixture(autouse=True)
def isolate_language():
    previous = current_language()
    yield
    set_language(previous)


@pytest.mark.parametrize("language", ["ja", "en"])
def test_missing_recognizer_stops_before_any_action(monkeypatch, language):
    def unavailable(*args, **kwargs):
        raise speech.EnglishRecognizerMissing()

    monkeypatch.setattr(speech, "listen", unavailable)
    monkeypatch.setattr(english, "listen", unavailable)
    events = []
    stop = threading.Event()

    def collect(*args):
        events.append(args)
        stop.set()

    set_language(language)
    app.worker(Config(language=language), stop, collect)
    assert events == [("missing",)]
    assert ("英語" if language == "ja" else "English") in t("missing_recognizer")


def test_save_updates_language_only_after_persistence(monkeypatch):
    calls = []
    monkeypatch.setattr(app.windows, "startup", lambda _: None)
    monkeypatch.setattr(Config, "save", lambda _: calls.append(current_language()))
    set_language("en")
    instance = app.App.__new__(app.App)
    instance.root = SimpleNamespace(withdraw=lambda: None)
    instance.config = Config(language="en", voice_mode=True)
    instance.restart = lambda: calls.append(t("listening"))
    instance.settings = lambda: calls.append(t("open_settings"))
    instance.save(Config(language="ja", voice_mode=True))
    assert calls == ["en", "待機中", "設定を開く"]
    assert instance.config.voice_mode


def test_failed_save_preserves_ui_language(monkeypatch):
    def failed(_):
        raise OSError("write failed")

    monkeypatch.setattr(app.windows, "startup", lambda _: None)
    monkeypatch.setattr(Config, "save", failed)
    set_language("ja")
    instance = app.App.__new__(app.App)
    instance.config = Config(language="ja")
    with pytest.raises(OSError):
        instance.save(Config(language="en"))
    assert instance.config.language == current_language() == "ja"

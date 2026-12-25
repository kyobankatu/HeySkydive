"""Settings and wake language must remain independent."""

from types import SimpleNamespace

import pytest

from heyskydive import app
from heyskydive.config import Config
from heyskydive.i18n import current_language, set_language, t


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

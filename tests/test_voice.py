import pytest

from heyskydive import voice
from heyskydive.config import Config


def test_voice_is_explicit():
    assert not Config().voice_mode
    with pytest.raises(ValueError):
        Config(voice_mode="false")


def test_no_click_without_mic(monkeypatch):
    monkeypatch.setattr(voice, "find_mic", lambda: None)
    monkeypatch.setattr(voice, "click", lambda target: pytest.fail("unexpected click"))
    with pytest.raises(OSError):
        voice.activate()


def test_wrong_window_is_not_clicked(monkeypatch):
    monkeypatch.setattr(voice.user, "GetAsyncKeyState", lambda k: 0)
    monkeypatch.setattr(voice.user, "SetCursorPos", lambda x, y: True)
    monkeypatch.setattr(voice.gui, "GetCursorPos", lambda: (45, 67))
    monkeypatch.setattr(voice.win32api, "SetCursorPos", lambda pos: None)
    monkeypatch.setattr(voice, "find_mic", lambda: (999, 45, 67))
    monkeypatch.setattr(
        voice.win32api, "mouse_event", lambda *args: pytest.fail("unexpected click")
    )
    with pytest.raises(OSError):
        voice.click((123, 45, 67))


def test_voice_requires_transition(monkeypatch):
    target = (123, 45, 67)
    clicks = []
    monkeypatch.setattr(voice, "find_mic", lambda: target)
    monkeypatch.setattr(voice, "click", clicks.append)
    monkeypatch.setattr(voice.time, "sleep", lambda _: None)
    with pytest.raises(OSError):
        voice.activate()
    assert clicks == [target]
    monkeypatch.setattr(voice, "find_mic", lambda: target if len(clicks) == 1 else None)
    voice.activate()
    assert clicks == [target, target]


def test_complete_press_before_restore(monkeypatch):
    calls = []
    target = (123, 45, 67)
    monkeypatch.setattr(voice.user, "GetAsyncKeyState", lambda k: 0)
    monkeypatch.setattr(voice.user, "SetCursorPos", lambda x, y: True)
    monkeypatch.setattr(voice.gui, "GetCursorPos", lambda: target[1:])
    monkeypatch.setattr(
        voice.win32api, "SetCursorPos", lambda pos: calls.append("restore")
    )
    monkeypatch.setattr(voice, "find_mic", lambda: target)
    monkeypatch.setattr(
        voice.win32api, "mouse_event", lambda flags, *args: calls.append(flags)
    )
    voice.click(target)
    assert calls == [2, 4, "restore"]

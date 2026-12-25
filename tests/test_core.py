import ctypes
from types import SimpleNamespace

import pytest

from heyskydive import config, windows
from heyskydive.config import Config, Gate, keys


def test_roundtrip(tmp_path):
    path = tmp_path / "nested" / "config.json"
    assert Config.load(path) == Config()
    cfg = Config(microphone="マイク", start_with_windows=True)
    cfg.save(path)
    assert Config.load(path) == cfg


@pytest.mark.parametrize(
    "values",
    [
        {"hotkey": "Shift+Shift+Space"},
        {"hotkey": "A"},
        {"hotkey": "ctrl+alt"},
        {"hotkey": "ctrl+enter"},
        {"sensitivity": True},
        {"sensitivity": 3},
        {"cooldown_seconds": 0},
        {"start_with_windows": "false"},
        {"detector": "other"},
    ],
)
def test_invalid(values):
    with pytest.raises(ValueError):
        Config(**values)


def test_gate(monkeypatch):
    now = 0
    monkeypatch.setattr(config.time, "monotonic", lambda: now)
    gate = Gate()
    assert not gate.accept(Config(), -1)
    assert gate.accept(Config(), 0)
    now = 4.99
    assert not gate.accept(Config(), 1)
    now = 5
    assert gate.accept(Config(sensitivity=2), -1)
    now = 11
    assert not gate.accept(Config(sensitivity=0), 0)


def test_hotkey(monkeypatch):
    events = []

    def send(count, batch, size):
        assert size == (40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28)
        events.extend(
            (event.payload.keyboard.vk, event.payload.keyboard.flags) for event in batch
        )
        return count

    fake = SimpleNamespace(GetAsyncKeyState=lambda k: 0, SendInput=send)
    monkeypatch.setattr(windows, "user", fake)
    assert windows.shortcut(Config().hotkey)
    assert events == [(17, 0), (16, 0), (32, 0), (32, 2), (16, 2), (17, 2)]
    assert keys("Alt+F8") == [18, 119]
    fake.GetAsyncKeyState = lambda k: 0x8000
    assert not windows.shortcut("alt+f8")
    assert len(events) == 6


def test_partial_input(monkeypatch):
    calls = []

    def send(count, batch, size):
        calls.append([(e.payload.keyboard.vk, e.payload.keyboard.flags) for e in batch])
        return 2

    monkeypatch.setattr(
        windows, "user", SimpleNamespace(GetAsyncKeyState=lambda k: 0, SendInput=send)
    )
    with pytest.raises(OSError):
        windows.shortcut(Config().hotkey)
    assert calls[-1] == [(16, 2), (17, 2)]

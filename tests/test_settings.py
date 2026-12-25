import sys
import tkinter as tk
from types import SimpleNamespace

import pytest

from heyskydive import __main__, windows
from heyskydive.app import App, icon
from heyskydive.config import Config
from heyskydive.settings import Settings


def test_status_uses_current_activity(monkeypatch):
    app = App.__new__(App)
    app.active = False
    app.tray = SimpleNamespace(update_menu=lambda: None)
    app.status = SimpleNamespace(set=lambda text: None)
    seen = []
    app.panel = SimpleNamespace(update_status=lambda: seen.append(app.active))
    monkeypatch.setattr("heyskydive.app.icon", lambda active: None)
    app.display("待機中", True)
    app.display("一時停止中")
    assert seen == [True, False]


@pytest.mark.parametrize("flag", ["--self-test", "--test-voice"])
def test_retired_flags_do_not_start_app(monkeypatch, flag):
    monkeypatch.setattr(sys, "argv", ["HeySkydive", flag])
    monkeypatch.setattr(
        windows, "single_instance", lambda *_: pytest.fail("unexpected launch")
    )
    assert __main__.main() == 2


def test_settings_modes(monkeypatch):
    root = tk.Tk()
    root.withdraw()
    saved = []
    app = SimpleNamespace(
        config=Config(hotkey="Alt+F8"),
        active=True,
        paused=False,
        status=tk.StringVar(root, "待機中"),
        save=saved.append,
    )
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    devices = SimpleNamespace(devices=lambda: {"mic1": "External"})
    try:
        panel = Settings(root, app, lambda engine: devices, icon())
        assert panel.shortcut.grid_info() and not panel.notice.grid_info()
        panel.hotkey.set("invalid")
        panel.voice.set(True)
        panel.render_mode()
        assert not panel.shortcut.grid_info() and panel.notice.grid_info()
        panel.mic.current(1)
        panel.save()
        assert saved == [Config(voice_mode=True, hotkey="Alt+F8", microphone="mic1")]
        app.paused = True
        app.active = False
        app.status.set("一時停止中")
        panel.update_status()
        assert panel.pause.cget("text") == "再開"
    finally:
        root.destroy()


def test_cancel_discards_unsaved_changes(monkeypatch):
    app = App.__new__(App)
    app.root = tk.Tk()
    app.root.withdraw()
    app.panel = None
    app.config = Config()
    app.paused = True
    app.active = False
    app.status = tk.StringVar(app.root, "一時停止中")
    monkeypatch.setattr(
        "heyskydive.app.backend", lambda _: SimpleNamespace(devices=lambda: {})
    )
    try:
        app.settings()
        app.panel.delay.set("33")
        app.root.withdraw()
        app.settings()
        assert app.panel.delay.get() == "5"
    finally:
        app.root.destroy()

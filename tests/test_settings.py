import sys
import tkinter as tk
from types import SimpleNamespace

import pytest

from heyskydive import __main__, windows
from heyskydive.app import App, icon
from heyskydive.config import Config
from heyskydive.i18n import current_language, set_language, t
from heyskydive.settings import Settings


@pytest.fixture(scope="module")
def tk_session():
    root = tk.Tk()
    root.withdraw()
    yield root
    root.destroy()


def test_status_uses_current_activity(monkeypatch):
    app = App.__new__(App)
    app.active = False
    app.tray = SimpleNamespace(update_menu=lambda: None)
    app.status = SimpleNamespace(set=lambda text: None)
    seen = []
    app.panel = SimpleNamespace(update_status=lambda: seen.append(app.active))
    monkeypatch.setattr("heyskydive.app.icon", lambda active: None)
    app.display(t("listening"), True)
    app.display(t("paused"))
    assert seen == [True, False]


@pytest.mark.parametrize("flag", ["--self-test", "--test-voice"])
def test_retired_flags_do_not_start_app(monkeypatch, flag):
    monkeypatch.setattr(sys, "argv", ["HeySkydive", flag])
    monkeypatch.setattr(
        windows, "single_instance", lambda *_: pytest.fail("unexpected launch")
    )
    assert __main__.main() == 2


@pytest.mark.parametrize("language, resume", [("ja", "再開"), ("en", "Resume")])
@pytest.mark.parametrize("frozen", [True, False])
def test_settings_modes(monkeypatch, language, resume, frozen, tk_session):
    set_language(language)
    root = tk.Toplevel(tk_session)
    root.withdraw()
    saved = []
    app = SimpleNamespace(
        config=Config(hotkey="Alt+F8", language=language),
        active=True,
        paused=False,
        status_error=False,
        status=tk.StringVar(root, t("listening")),
        save=saved.append,
    )
    monkeypatch.setattr(sys, "frozen", frozen, raising=False)
    devices = SimpleNamespace(devices=lambda: {"mic1": "External"})
    try:
        panel = Settings(root, app, lambda engine: devices, icon())
        panel.place(x=0, y=0)
        root.update_idletasks()
        size = panel.winfo_width(), panel.winfo_height()
        assert panel.language.instate(["readonly"])
        assert tuple(panel.language["values"]) == ("English", "日本語")
        assert panel.language.get() == ("日本語" if language == "ja" else "English")
        selected = "ja" if language == "en" else "en"
        panel.language.current(1 if selected == "ja" else 0)
        assert panel.language.get() == ("日本語" if selected == "ja" else "English")
        assert current_language() == language
        assert panel.pause.cget("text") == t("pause")
        assert panel.mic.get() == t("default_mic")
        assert panel.shortcut.grid_info() and not panel.notice.grid_info()
        panel.hotkey.set("invalid")
        panel.voice.set(True)
        panel.render_mode()
        assert not panel.shortcut.grid_info() and panel.notice.grid_info()
        root.update_idletasks()
        assert (panel.winfo_width(), panel.winfo_height()) == size
        assert panel.notice.winfo_width() >= panel.notice.winfo_reqwidth()
        assert (
            panel.notice.winfo_y() + panel.notice.winfo_height() <= panel.mic.winfo_y()
        )
        panel.mic.current(1)
        panel.save()
        assert saved == [
            Config(
                voice_mode=True, hotkey="Alt+F8", microphone="mic1", language=selected
            )
        ]
        app.status_error = True
        app.status.set("Error")
        panel.update_status()
        assert panel.error.cget("text") == "Error"
        assert panel.error.winfo_manager() == "pack"
        assert panel.state_label.cget("text").endswith(t("listening"))
        app.active = False
        panel.update_status()
        assert panel.state_label.cget("text").endswith(t("reconnecting"))
        app.status_error = False
        for key in ("connecting", "listening"):
            app.status.set(t(key))
            panel.update_status()
            assert not panel.error.winfo_manager()
        app.status_error = True
        app.paused = True
        app.status.set("English speech recognition is unavailable.")
        panel.update_status()
        assert panel.state_label.cget("text").endswith(t("paused"))
        assert panel.error.cget("text") == app.status.get()
        assert panel.error.winfo_manager() == "pack"
        app.status_error = False
        app.status.set(t("paused"))
        panel.update_status()
        assert panel.pause.cget("text") == resume
        assert not panel.error.winfo_manager()
    finally:
        root.destroy()


def test_cancel_discards_unsaved_changes(monkeypatch, tk_session):
    app = App.__new__(App)
    app.root = tk.Toplevel(tk_session)
    app.root.withdraw()
    app.panel = None
    app.config = Config(language="en")
    app.paused = True
    app.active = False
    app.status_error = False
    app.status = tk.StringVar(app.root, t("paused"))
    monkeypatch.setattr(
        "heyskydive.app.backend", lambda _: SimpleNamespace(devices=lambda: {})
    )
    try:
        app.settings()
        app.panel.delay.set("33")
        app.panel.language.current(1)
        app.root.withdraw()
        app.settings()
        assert app.panel.language.get() == "English"
        assert app.panel.delay.get() == "5"
    finally:
        app.root.destroy()


@pytest.mark.parametrize("language", ["ja", "en"])
def test_device_and_save_errors_are_localized(monkeypatch, language, tk_session):
    set_language(language)
    errors = []

    def fail(*args):
        raise OSError("untranslated system detail")

    monkeypatch.setattr(
        "heyskydive.settings.messagebox.showerror",
        lambda title, body, **kw: errors.append((title, body)),
    )
    root = tk.Toplevel(tk_session)
    root.withdraw()
    try:
        app = SimpleNamespace(
            config=Config(language=language),
            active=False,
            paused=True,
            status_error=False,
            status=tk.StringVar(root, t("paused")),
            save=fail,
        )
        panel = Settings(root, app, fail, icon())
        panel.save()
        if language == "ja":
            assert errors == [
                (
                    "マイクを取得できません",
                    "マイクのアクセス許可を確認し、もう一度お試しください。",
                ),
                (
                    "設定を保存できません",
                    "設定内容と書き込み権限を確認し、もう一度お試しください。",
                ),
            ]
        else:
            assert errors == [
                ("Couldn’t list microphones", "Check microphone access and try again."),
                (
                    "Couldn’t save settings",
                    "Check your settings and write permissions, then try again.",
                ),
            ]
    finally:
        root.destroy()

import queue
import sys
import threading
import tkinter as tk
import winsound
from tkinter import messagebox

import pystray
import pythoncom
from PIL import Image, ImageDraw, ImageTk

from . import speech, voice, windows
from .config import Config, Gate
from .i18n import set_language, t
from .settings import Settings


def icon(active=True):
    image = Image.new("RGBA", (128, 128))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, 127, 127), 32, "#10223e")
    color = "#47e0bb" if active else "#9daec5"
    draw.rounded_rectangle((47, 14, 81, 72), 17, color)
    draw.arc((29, 20, 99, 91), 0, 180, "white", 9)
    draw.line((64, 88, 64, 111), "white", 9)
    draw.line((42, 110, 86, 110), color, 9)
    return image


def backend(name):
    if name == "SAPI":
        return speech
    from . import neural

    return neural


def listen(settings, stop, post):
    args = (
        settings.microphone,
        lambda score: post("wake", score),
        stop,
        lambda: post("ready"),
    )
    try:
        backend(settings.detector).listen(*args)
    except speech.EnglishRecognizerMissing:
        from . import english

        english.listen(*args)


def worker(settings, stop, post):
    pythoncom.CoInitialize()
    try:
        while not stop.is_set():
            try:
                listen(settings, stop, post)
            except speech.EnglishRecognizerMissing:
                post("missing")
                return
            except Exception:
                post("error")
                stop.wait(5)
    finally:
        pythoncom.CoUninitialize()


class App:
    def __init__(self, paused=False, *, manual=True):
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("HeySkydive")
        self.root.resizable(False, False)
        self.root.iconphoto(True, ImageTk.PhotoImage(icon()))
        self.root.protocol("WM_DELETE_WINDOW", self.root.withdraw)
        self.events = queue.Queue()
        self.gate = Gate()
        self.stop = threading.Event()
        self.thread = None
        self.status = tk.StringVar()
        self.status_error = False
        self.panel = None
        self.paused = paused
        self.missing_recognizer = False
        self.active = False
        try:
            self.config = Config.load()
            set_language(self.config.language)
            if getattr(sys, "frozen", False) and self.config.detector != "SAPI":
                raise ValueError("Unsupported engine")
        except (ValueError, TypeError, OSError):
            self.config = Config()
            self.paused = True
            messagebox.showwarning(t("config_error"), t("config_recover"))
        if manual and getattr(sys, "frozen", False) and self.config.start_with_windows:
            try:
                windows.startup(True)
            except windows.StartupError:
                messagebox.showwarning("HeySkydive", t("startup_error"))
        item = pystray.MenuItem
        self.tray = pystray.Icon(
            "HeySkydive",
            icon(False),
            "HeySkydive",
            pystray.Menu(
                item(
                    lambda _: t("open_settings"),
                    lambda: self.post("settings"),
                    default=True,
                ),
                item(
                    lambda _: t("resume" if self.paused else "pause"),
                    lambda: self.post("toggle"),
                ),
                pystray.Menu.SEPARATOR,
                item(lambda _: t("quit"), lambda: self.post("quit")),
            ),
        )
        self.tray.run_detached()
        self.restart()
        self.root.after(60, self.poll)

    def post(self, kind, data=None):
        self.events.put((None, kind, data))

    def settings(self):
        if self.root.state() == "withdrawn":
            if self.panel:
                self.panel.destroy()
            self.panel = Settings(self.root, self, backend, icon())
            self.panel.pack(fill="both", expand=True)
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def save(self, new):
        if new.detector == "openWakeWord":
            backend(new.detector).Detector()
        windows.startup(new.start_with_windows)
        try:
            new.save()
        except OSError:
            windows.startup(self.config.start_with_windows)
            raise
        changed = new.language != self.config.language
        self.config = new
        set_language(new.language)
        self.restart()
        self.root.withdraw()
        if changed:
            self.settings()

    def display(self, text, active=False, *, error=False):
        self.status_error = error
        self.active = active
        self.status.set(text)
        if self.panel:
            self.panel.update_status()
        self.tray.title = ("HeySkydive • " + text)[:60]
        self.tray.icon = icon(active)
        self.tray.update_menu()

    def restart(self):
        self.stop.set()
        if not self.paused or self.config.detector != "SAPI":
            self.missing_recognizer = False
        if self.missing_recognizer:
            self.display(t("missing_recognizer"), error=True)
            return
        self.display(t("paused" if self.paused else "connecting"))

    def poll(self):
        if windows.settings_requested():
            self.settings()
        while not self.events.empty():
            source, kind, data = self.events.get()
            if source is not None and (source is not self.stop or source.is_set()):
                continue
            if kind == "quit":
                self.stop.set()
                self.tray.stop()
                if self.thread:
                    self.thread.join(timeout=2)
                self.root.destroy()
                return
            if kind == "toggle":
                self.paused = not self.paused
                self.restart()
            if kind == "settings":
                self.settings()
            if kind == "missing":
                self.stop.set()
                self.paused = True
                self.missing_recognizer = True
                self.display(t("missing_recognizer"), error=True)
                if self.root.state() == "withdrawn":
                    self.notify(t("missing_recognizer"))
            if kind == "error":
                self.display(t("audio_retry"), error=True)
            if kind == "ready":
                self.display(t("listening"), True)
            if kind == "wake" and self.active and self.gate.accept(self.config, data):
                try:
                    if self.config.voice_mode:
                        voice.activate()
                    elif not windows.shortcut(self.config.hotkey):
                        continue
                    self.display(t("listening"), True)
                    if self.config.notification_sound:
                        winsound.PlaySound(
                            "SystemAsterisk", winsound.SND_ALIAS | winsound.SND_ASYNC
                        )
                except OSError as error:
                    self.display(str(error), True, error=True)
                    self.notify(str(error))
        if not self.paused and (not self.thread or not self.thread.is_alive()):
            self.stop = token = threading.Event()

            def report(kind, data=None):
                self.events.put((token, kind, data))

            self.thread = threading.Thread(
                target=worker, args=(self.config, token, report), daemon=True
            )
            self.thread.start()
        self.root.after(60, self.poll)

    def notify(self, text):
        try:
            self.tray.notify(text, "HeySkydive")
        except NotImplementedError:
            pass

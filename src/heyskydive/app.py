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


def worker(settings, stop, post):
    pythoncom.CoInitialize()
    try:
        while not stop.is_set():
            try:
                backend(settings.detector).listen(
                    settings.microphone,
                    lambda score: post("wake", score),
                    stop,
                    lambda: post("ready"),
                )
            except Exception as error:
                post("error", str(error))
                stop.wait(5)
    finally:
        pythoncom.CoUninitialize()


class App:
    def __init__(self, paused=False):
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
        self.status = tk.StringVar(value="一時停止中")
        self.panel = None
        self.paused = paused
        self.active = False
        try:
            self.config = Config.load()
            if getattr(sys, "frozen", False) and self.config.detector != "SAPI":
                raise ValueError("openWakeWord はソース版専用です")
        except (ValueError, TypeError, OSError) as error:
            self.config = Config()
            self.paused = True
            messagebox.showwarning(
                "設定を読み込めません", f"{error}\n設定を確認して保存してください。"
            )
        item = pystray.MenuItem
        self.tray = pystray.Icon(
            "HeySkydive",
            icon(False),
            "HeySkydive",
            pystray.Menu(
                item("設定を開く", lambda: self.post("settings"), default=True),
                item(
                    lambda _: "再開" if self.paused else "一時停止",
                    lambda: self.post("toggle"),
                ),
                pystray.Menu.SEPARATOR,
                item("終了", lambda: self.post("quit")),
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
        self.config = new
        self.restart()
        self.root.withdraw()

    def display(self, text, active=False):
        self.active = active
        self.status.set(text)
        if self.panel:
            self.panel.update_status()
        self.tray.title = ("HeySkydive • " + text)[:60]
        self.tray.icon = icon(active)
        self.tray.update_menu()

    def restart(self):
        self.stop.set()
        self.display("一時停止中" if self.paused else "接続中…")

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
            if kind == "error":
                self.display("再試行中 • " + data)
            if kind == "ready":
                self.display("待機中", True)
            if kind == "wake" and self.active and self.gate.accept(self.config, data):
                try:
                    if self.config.voice_mode:
                        voice.activate()
                    elif not windows.shortcut(self.config.hotkey):
                        continue
                    self.display("待機中", True)
                    if self.config.notification_sound:
                        winsound.PlaySound(
                            "SystemAsterisk", winsound.SND_ALIAS | winsound.SND_ASYNC
                        )
                except OSError as error:
                    self.display(str(error), True)
                    try:
                        self.tray.notify(str(error), "HeySkydive")
                    except NotImplementedError:
                        pass
        if not self.paused and (not self.thread or not self.thread.is_alive()):
            self.stop = token = threading.Event()

            def report(kind, data=None):
                self.events.put((token, kind, data))

            self.thread = threading.Thread(
                target=worker, args=(self.config, token, report), daemon=True
            )
            self.thread.start()
        self.root.after(60, self.poll)

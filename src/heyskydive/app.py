import queue
import sys
import threading
import time
import tkinter as tk
import webbrowser
import winsound
from tkinter import messagebox, ttk

import pystray
import pythoncom
from PIL import Image, ImageDraw, ImageTk

from . import speech, voice, windows
from .config import Config, Gate

URL = "https://github.com/kyobankatu/HeySkydive"
LEVELS = ("低", "標準", "高")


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
                    **({"report": post} if settings.detector == "SAPI" else {}),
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
        self.level = tk.IntVar()
        self.heard = tk.StringVar(value="呼びかけを待っています")
        self.action = tk.StringVar(value="操作なし")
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
                item("GitHub", lambda: webbrowser.open(URL)),
                item("終了", lambda: self.post("quit")),
            ),
        )
        self.tray.run_detached()
        self.restart()
        self.root.after(60, self.poll)

    def post(self, kind, data=None):
        self.events.put((None, kind, data))

    def display(self, text, active=False):
        self.status.set(text)
        self.active = active
        self.tray.title = ("HeySkydive • " + text)[:60]
        self.tray.icon = icon(active)
        self.tray.update_menu()

    def restart(self):
        self.stop.set()
        self.level.set(0)
        self.display("一時停止中" if self.paused else "接続中…")

    def poll(self):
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
                self.display("待機中 • Hey Skydive", True)
            if kind == "level":
                self.level.set(data)
            if kind == "heard":
                self.heard.set(time.strftime("%H:%M:%S ") + data)
            if kind == "test" and self.config.voice_mode and not self.paused:
                self.test_voice()
            if kind == "wake" and self.active and data < 1 - self.config.sensitivity:
                self.heard.set(self.heard.get() + " • 感度の閾値未満")
            if kind == "wake" and self.active and self.gate.accept(self.config, data):
                try:
                    if self.config.voice_mode:
                        if not self.test_voice():
                            continue
                    elif not windows.shortcut(self.config.hotkey):
                        continue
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

    def test_voice(self):
        stamp = time.strftime("%H:%M:%S ")
        self.action.set(stamp + "マイクを確認中…")
        self.root.update_idletasks()
        try:
            voice.activate()
        except OSError as error:
            self.action.set(stamp + str(error))
            self.display(str(error), True)
            return False
        self.action.set(stamp + "クリック後にマイク表示が変化しました")
        self.display("待機中 • Hey Skydive", True)
        return True

    def settings(self):
        root = self.root
        for child in root.winfo_children():
            child.destroy()
        cfg = self.config
        frame = ttk.Frame(root, padding=24)
        frame.pack()
        ttk.Label(frame, text="HeySkydive", font=("Segoe UI", 19, "bold")).grid(
            sticky="w"
        )
        ttk.Label(
            frame, textvariable=self.status, wraplength=380, foreground="#086b65"
        ).grid(row=1, columnspan=2, sticky="w", pady=(2, 18))
        for i, label in enumerate(
            (
                "音声認識",
                "入力デバイス",
                "認識感度",
                "連続検知防止（秒）",
                "ショートカット",
            ),
            2,
        ):
            ttk.Label(frame, text=label).grid(
                row=i, column=0, sticky="w", padx=(0, 16), pady=8
            )

        def combo(row, values, value):
            box = ttk.Combobox(frame, values=values, width=32, state="readonly")
            box.set(value)
            box.grid(row=row, column=1, sticky="ew")
            return box

        engines = ["SAPI"]
        if not getattr(sys, "frozen", False):
            engines.append("openWakeWord")
        engine = combo(2, engines, cfg.detector if cfg.detector in engines else "SAPI")
        mic = combo(3, [], "")
        ids = []

        def refresh(event=None):
            try:
                devices = backend(engine.get()).devices()
            except Exception as error:
                messagebox.showerror("音声認識", str(error))
                engine.set("SAPI")
                devices = speech.devices()
            ids[:] = ["", *devices]
            names = ["Windows の既定", *devices.values()]
            if cfg.detector == engine.get() and cfg.microphone not in ids:
                ids.append(cfg.microphone)
                names.append("未接続のデバイス")
            mic["values"] = names
            mic.current(ids.index(cfg.microphone) if cfg.microphone in ids else 0)

        engine.bind("<<ComboboxSelected>>", refresh)
        refresh()
        level = combo(4, LEVELS, LEVELS[cfg.sensitivity])
        delay = ttk.Spinbox(frame, from_=1, to=120)
        delay.set(cfg.cooldown_seconds)
        delay.grid(row=5, column=1, sticky="ew")
        hotkey = ttk.Entry(frame)
        hotkey.insert(0, cfg.hotkey)
        hotkey.grid(row=6, column=1, sticky="ew")
        sound = tk.BooleanVar(value=cfg.notification_sound)
        login = tk.BooleanVar(value=cfg.start_with_windows)
        voice_mode = tk.BooleanVar(value=cfg.voice_mode)
        for row, (label, flag) in enumerate(
            (
                ("検知時に確認音を鳴らす", sound),
                ("Windows ログイン時に起動する", login),
                ("音声モードを開始（Skydive に画面と音声を共有）", voice_mode),
            ),
            7,
        ):
            ttk.Checkbutton(frame, text=label, variable=flag).grid(
                row=row, columnspan=2, sticky="w", pady=5
            )

        def save():
            try:
                new = Config(
                    ids[mic.current()],
                    level.current(),
                    int(delay.get()),
                    hotkey.get(),
                    sound.get(),
                    login.get(),
                    engine.get(),
                    voice_mode.get(),
                )
                if new.detector == "openWakeWord":
                    backend(new.detector).Detector()
                windows.startup(new.start_with_windows)
                try:
                    new.save()
                except OSError:
                    windows.startup(cfg.start_with_windows)
                    raise
            except Exception as error:
                messagebox.showerror("設定を保存できません", str(error))
                return
            self.config = new
            self.restart()
            root.withdraw()

        ttk.Button(frame, text="キャンセル", command=root.withdraw).grid(
            row=10, sticky="w", pady=(18, 0)
        )
        ttk.Button(frame, text="保存", command=save).grid(
            row=10, column=1, sticky="e", pady=(18, 0)
        )
        if cfg.detector == "SAPI":
            ttk.Label(frame, text="マイク入力").grid(row=11, sticky="w", pady=(14, 0))
            ttk.Progressbar(frame, variable=self.level, maximum=100).grid(
                row=11, column=1, sticky="ew", pady=(14, 0)
            )
            ttk.Label(frame, textvariable=self.heard, wraplength=375).grid(
                row=12, columnspan=2, sticky="w", pady=6
            )
        ttk.Label(frame, textvariable=self.action, wraplength=375).grid(
            row=13, columnspan=2, sticky="w"
        )
        if cfg.voice_mode:
            ttk.Button(
                frame,
                text="音声接続をテスト（画面と音声を共有）",
                command=lambda: self.post("test"),
            ).grid(row=14, columnspan=2, sticky="ew", pady=(12, 0))
        root.deiconify()
        root.lift()

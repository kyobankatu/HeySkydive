"""The settings window edits a draft until Save. Pause takes effect immediately."""

import sys
import tkinter as tk
from tkinter import messagebox, ttk

from PIL import ImageTk

from .config import Config
from .i18n import LANGUAGES, t
from .windows import StartupError

NAVY = "#10223e"
TEAL = "#006d64"
MINT = "#6ce6c6"
INK = "#182e45"
MUTED = "#50647b"
PAPER = "#ffffff"
BORDER = "#dce4eb"
SOFT = "#f1f5f8"
FONT = ("Yu Gothic UI", 10)
BOLD = (*FONT, "bold")


def button(parent, text, command, bg=SOFT, fg=INK):
    return tk.Button(
        parent,
        text=text,
        command=command,
        font=BOLD,
        bg=bg,
        fg=fg,
        activebackground="#ccf3eb",
        activeforeground=NAVY,
        relief="flat",
        borderwidth=0,
        padx=16,
        pady=6,
        cursor="hand2",
    )


def choice(parent, variable, options, change=None):
    bar = tk.Frame(parent, bg=BORDER, padx=1, pady=1)
    for i, (value, label) in enumerate(options):
        bar.columnconfigure(i, weight=1, uniform="option")
        tk.Radiobutton(
            bar,
            text=label,
            variable=variable,
            value=value,
            command=change,
            indicatoron=False,
            relief="flat",
            offrelief="flat",
            borderwidth=0,
            font=BOLD,
            bg=SOFT,
            fg=INK,
            selectcolor="#93ead5",
            activebackground="#c8f4eb",
            activeforeground=NAVY,
            cursor="hand2",
            pady=6,
        ).grid(row=0, column=i, sticky="ew", padx=(int(i > 0), 0))
    return bar


class Settings(tk.Frame):
    def __init__(self, root, app, backend, image):
        super().__init__(root, bg=PAPER)
        self.app = app
        self.backend = backend
        cfg = app.config
        self.voice = tk.BooleanVar(self, cfg.voice_mode)
        self.sensitivity = tk.IntVar(self, cfg.sensitivity)
        self.delay = tk.StringVar(self, str(cfg.cooldown_seconds))
        self.hotkey = tk.StringVar(self, cfg.hotkey)
        self.sound = tk.BooleanVar(self, cfg.notification_sound)
        self.login = tk.BooleanVar(self, cfg.start_with_windows)
        self.engine = tk.StringVar(self, cfg.detector)
        self.ids = []
        self.header(image)
        body = tk.Frame(self, bg=PAPER, padx=24, pady=16)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1, minsize=292)

        def label(row, text):
            tk.Label(body, text=text, bg=PAPER, fg=INK, font=BOLD).grid(
                row=row, column=0, sticky="w", pady=9, padx=(0, 22)
            )

        def divider(row):
            tk.Frame(body, bg=BORDER, height=1).grid(
                row=row, columnspan=2, sticky="ew", pady=10
            )

        label(0, t("on_wake"))
        choice(
            body,
            self.voice,
            [(True, t("voice")), (False, t("text"))],
            self.render_mode,
        ).grid(row=0, column=1, sticky="ew")
        self.notice = tk.Label(
            body,
            bg="#effaf7",
            fg="#15584e",
            font=FONT,
            justify="left",
            text=t("sharing"),
            wraplength=390,
            padx=10,
            pady=8,
        )
        self.notice.grid(row=1, columnspan=2, sticky="ew", pady=(4, 0))
        self.key_label = tk.Label(body, text=t("shortcut"), font=BOLD, bg=PAPER, fg=INK)
        self.key_label.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.shortcut = ttk.Entry(body, textvariable=self.hotkey, font=("Segoe UI", 11))
        self.shortcut.grid(row=1, column=1, sticky="ew", ipady=3, pady=(4, 0))
        body.rowconfigure(1, minsize=self.notice.winfo_reqheight() + 4)
        self.render_mode()
        divider(2)
        if not getattr(sys, "frozen", False):
            label(3, t("engine"))
            engines = ttk.Combobox(
                body,
                values=["SAPI", "openWakeWord"],
                state="readonly",
                font=FONT,
                textvariable=self.engine,
            )
            engines.grid(row=3, column=1, sticky="ew", ipady=3)
            engines.bind("<<ComboboxSelected>>", self.refresh)
        label(4, t("microphone"))
        self.mic = ttk.Combobox(body, state="readonly", font=FONT, width=31)
        self.mic.grid(row=4, column=1, sticky="ew", ipady=3)
        self.refresh()
        label(5, t("sensitivity"))
        levels = (t("low"), t("normal"), t("high"))
        choice(body, self.sensitivity, list(enumerate(levels))).grid(
            row=5, column=1, sticky="ew"
        )
        label(6, t("cooldown"))
        interval = tk.Frame(body, bg=PAPER)
        interval.grid(row=6, column=1, sticky="w")
        ttk.Spinbox(
            interval,
            from_=1,
            to=120,
            width=5,
            font=FONT,
            textvariable=self.delay,
            justify="center",
        ).pack(side="left", ipady=2)
        tk.Label(interval, text=t("seconds"), bg=PAPER, fg=MUTED, font=FONT).pack(
            side="left", padx=6
        )
        divider(7)
        for row, (text, var) in enumerate(
            (
                (t("sound"), self.sound),
                (t("startup"), self.login),
            ),
            8,
        ):
            tk.Checkbutton(
                body,
                text=text,
                variable=var,
                font=FONT,
                fg=INK,
                bg=PAPER,
                activebackground=PAPER,
                selectcolor=PAPER,
                cursor="hand2",
                padx=5,
            ).grid(row=row, columnspan=2, sticky="w", pady=2)

        divider(10)
        label(11, t("language"))
        names = {"en": "English", "ja": "日本語"}
        self.language = ttk.Combobox(
            body, state="readonly", font=FONT, values=[names[key] for key in LANGUAGES]
        )
        self.language.current(LANGUAGES.index(cfg.language))
        self.language.grid(row=11, column=1, sticky="ew", ipady=3)

        footer = tk.Frame(self, bg=SOFT, padx=24, pady=14)
        footer.pack(fill="x")
        button(footer, t("save"), self.save, TEAL, PAPER).pack(side="right")
        button(footer, t("cancel"), root.withdraw).pack(side="right", padx=6)
        root.bind("<Escape>", lambda _: root.withdraw())

    def header(self, image):
        top = tk.Frame(self, bg=NAVY, padx=20, pady=16)
        top.pack(fill="x")
        self.logo = ImageTk.PhotoImage(image.resize((44, 44)))
        tk.Label(top, image=self.logo, bg=NAVY).grid(
            row=0, column=0, rowspan=2, padx=(0, 10)
        )
        tk.Label(
            top, text="HeySkydive", font=("Segoe UI", 17, "bold"), bg=NAVY, fg=PAPER
        ).grid(row=0, column=1, sticky="w")
        top.columnconfigure(1, weight=1)
        self.state_label = tk.Label(top, font=FONT, bg=NAVY, fg=MINT)
        self.state_label.grid(row=1, column=1, sticky="w")
        self.pause = button(top, "", lambda: self.app.post("toggle"), "#233e5c", PAPER)
        self.pause.grid(row=0, column=2, rowspan=2)
        self.alert = tk.Frame(self, bg=PAPER)
        self.alert.pack(fill="x")
        self.error = tk.Label(
            self.alert,
            bg="#fff3e4",
            fg="#803c07",
            font=FONT,
            wraplength=390,
            padx=12,
            pady=8,
        )
        self.update_status()

    def update_status(self):
        app = self.app
        self.pause.configure(text=t("resume" if app.paused else "pause"))
        status = app.status.get()
        normal = not app.status_error
        if normal:
            caption = status
        elif app.paused:
            caption = t("paused")
        else:
            caption = t("listening" if app.active else "reconnecting")
        self.state_label.configure(
            text="●  " + caption, fg=MINT if app.active else "#d3dfec"
        )
        if normal:
            self.error.pack_forget()
        else:
            self.error.configure(text=status[:160])
            self.error.pack(fill="x")

    def render_mode(self):
        if self.voice.get():
            self.key_label.grid_remove()
            self.shortcut.grid_remove()
            self.notice.grid()
        else:
            self.notice.grid_remove()
            self.key_label.grid()
            self.shortcut.grid()

    def refresh(self, event=None):
        cfg = self.app.config
        try:
            devices = self.backend(self.engine.get()).devices()
        except Exception:
            messagebox.showerror(t("mic_error"), t("mic_help"), parent=self.master)
            devices = {}
        self.ids = ["", *devices]
        names = [t("default_mic"), *devices.values()]
        current = cfg.microphone if cfg.detector == self.engine.get() else ""
        if current not in self.ids:
            self.ids.append(current)
            names.append(t("missing_mic"))
        self.mic["values"] = names
        self.mic.current(self.ids.index(current))

    def save(self):
        try:
            if (
                not self.delay.get().isdecimal()
                or not 1 <= int(self.delay.get()) <= 120
            ):
                raise ValueError(t("invalid_delay"))
            cfg = Config(
                language=LANGUAGES[self.language.current()],
                microphone=self.ids[self.mic.current()],
                sensitivity=self.sensitivity.get(),
                cooldown_seconds=int(self.delay.get()),
                notification_sound=self.sound.get(),
                start_with_windows=self.login.get(),
                detector=self.engine.get(),
                voice_mode=self.voice.get(),
                hotkey=self.app.config.hotkey
                if self.voice.get()
                else self.hotkey.get().strip(),
            )
        except ValueError as error:
            messagebox.showerror(t("save_error"), str(error), parent=self.master)
            return
        try:
            self.app.save(cfg)
        except StartupError:
            messagebox.showerror(t("save_error"), t("startup_error"), parent=self.master)
        except Exception:
            messagebox.showerror(t("save_error"), t("save_help"), parent=self.master)

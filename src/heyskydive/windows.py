import ctypes as ct
import subprocess
import sys
import winreg
from ctypes import wintypes as w
from pathlib import Path

import win32api
import win32event

from .config import Config, keys
from .i18n import set_language, t

user = ct.WinDLL("user32", use_last_error=True)
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"


_show = None


def single_instance(show=True):
    global _show
    try:
        _show = win32event.CreateEvent(None, False, False, r"Local\HeySkydive.Settings")
    except win32api.error as error:
        if error.winerror != 5:
            raise
        if show:
            try:
                set_language(Config.load().language)
            except (OSError, TypeError, ValueError):
                set_language("system")
            user.MessageBoxW(None, t("tray_hint"), "HeySkydive", 64)
        return False
    if win32api.GetLastError() == 183:
        if show:
            win32event.SetEvent(_show)
        return False
    return True


def settings_requested():
    return _show is not None and win32event.WaitForSingleObject(_show, 0) == 0


def startup(enabled):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as key:
        if enabled:
            args = [sys.executable]
            if not getattr(sys, "frozen", False):
                args = [
                    str(Path(sys.executable).with_name("pythonw.exe")),
                    "-m",
                    "heyskydive",
                ]
            args.append("--background")
            winreg.SetValueEx(
                key, "HeySkydive", 0, winreg.REG_SZ, subprocess.list2cmdline(args)
            )
        else:
            try:
                winreg.DeleteValue(key, "HeySkydive")
            except FileNotFoundError:
                pass


class Keyboard(ct.Structure):
    _fields_ = [
        ("vk", w.WORD),
        ("scan", w.WORD),
        ("flags", w.DWORD),
        ("time", w.DWORD),
        ("extra", ct.c_size_t),
    ]


class Payload(ct.Union):
    _fields_ = [
        ("keyboard", Keyboard),
        ("mouse", ct.c_byte * (32 if ct.sizeof(ct.c_void_p) == 8 else 24)),
    ]


class Input(ct.Structure):
    _fields_ = [("type", w.DWORD), ("payload", Payload)]


def shortcut(hotkey):
    chord = keys(hotkey)
    if any(user.GetAsyncKeyState(k) & 0x8000 for k in {*chord, 16, 17, 18, 91, 92}):
        return False

    def send(seq):
        batch = (Input * len(seq))(
            *(Input(1, Payload(Keyboard(k, 0, flag))) for k, flag in seq)
        )
        return user.SendInput(len(seq), batch, ct.sizeof(Input))

    events = [(k, 0) for k in chord] + [(k, 2) for k in reversed(chord)]
    count = send(events)
    if count != len(events):
        held = min(count, len(events) - count)
        if held:
            send([(k, 2) for k in reversed(chord[:held])])
        raise OSError(t("shortcut_failed"))
    return True

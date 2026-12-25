import ctypes as ct
import subprocess
import sys
import winreg
from ctypes import wintypes as w
from pathlib import Path

from .config import keys

user = ct.WinDLL("user32", use_last_error=True)
kernel = ct.WinDLL("kernel32", use_last_error=True)
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"


def single_instance():
    kernel.CreateMutexW.restype = w.HANDLE
    handle = kernel.CreateMutexW(None, False, r"Local\HeySkydive.Tray")
    if not handle:
        raise ct.WinError(ct.get_last_error())
    return ct.get_last_error() != 183  # handle held until process exits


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
        raise OSError("繧ｷ繝ｧ繝ｼ繝医き繝・ヨ繧帝∽ｿ｡縺ｧ縺阪∪縺帙ｓ縺ｧ縺励◆")
    return True

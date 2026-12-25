"""Opt-in loopback. Register the test chord before sending anything."""

import time
from ctypes import byref, wintypes

from heyskydive.windows import shortcut, user


def check():
    message = wintypes.MSG()
    if not user.RegisterHotKey(None, 19, 7, 123):
        raise RuntimeError("Ctrl+Alt+Shift+F12 unavailable")
    try:
        if not shortcut("Ctrl+Alt+Shift+F12"):
            raise RuntimeError("Modifier held")
        for _ in range(100):
            if (
                user.PeekMessageW(byref(message), None, 0x312, 0x312, 1)
                and message.wParam == 19
            ):
                print("Received WM_HOTKEY")
                return
            time.sleep(0.01)
        raise RuntimeError("No WM_HOTKEY")
    finally:
        user.UnregisterHotKey(None, 19)


if __name__ == "__main__":
    check()

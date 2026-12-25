"""Locate the idle microphone in the compact Windows Skydive bar."""

import time

import pywintypes
import win32api
import win32con
import win32gui as gui
import win32process

from .windows import user


def microphone_shape(x, y, scale):
    # Sample a small patch in memory. Never capture the rest of the desktop.
    size = round(22 * scale)
    screen = gui.GetDC(0)
    try:
        dc = gui.CreateCompatibleDC(screen)
        try:
            bitmap = gui.CreateCompatibleBitmap(screen, size, size)
            try:
                old = gui.SelectObject(dc, bitmap)
                try:
                    gui.BitBlt(
                        dc,
                        0,
                        0,
                        size,
                        size,
                        screen,
                        x - size // 2,
                        y - size // 2,
                        win32con.SRCCOPY | 0x40000000,
                    )

                    def light(dx, dy):
                        pixel = gui.GetPixel(
                            dc,
                            size // 2 + round(dx * scale),
                            size // 2 + round(dy * scale),
                        )
                        return sum((pixel >> n) & 255 for n in (0, 8, 16)) / 3

                    bg = light(-9, -9)
                    # Capsule, U-shaped cradle and stem, with an empty centre.
                    ink = [
                        (-1, -7),
                        (0, -7),
                        (-3, -4),
                        (-3, -2),
                        (2, -4),
                        (2, -2),
                        (-1, 2),
                        (0, 2),
                        (-5, 1),
                        (4, 1),
                        (-1, 4),
                        (0, 4),
                        (-1, 6),
                    ]
                    gaps = [
                        (0, -4),
                        (0, -2),
                        (-6, -4),
                        (5, -4),
                        (-5, 6),
                        (5, 6),
                        (0, 9),
                    ]
                    return sum(abs(light(*p) - bg) > 35 for p in ink) >= 10 and all(
                        abs(light(*p) - bg) < 32 for p in gaps
                    )
                finally:
                    gui.SelectObject(dc, old)
            finally:
                gui.DeleteObject(bitmap)
        finally:
            gui.DeleteDC(dc)
    finally:
        gui.ReleaseDC(0, screen)


def owner(hwnd):
    return win32process.GetWindowThreadProcessId(hwnd)[1]


def find_mic():
    overlays = []

    def collect(hwnd, _):
        if (
            gui.IsWindowVisible(hwnd)
            and gui.GetClassName(hwnd) == "OpenAI.Skydive.Overlay"
        ):
            overlays.append(hwnd)

    gui.EnumWindows(collect, None)
    for hwnd in overlays:
        left, top, right, bottom = gui.GetWindowRect(hwnd)
        scale = user.GetDpiForWindow(hwnd) / 96
        if not (
            scale
            and abs((bottom - top) / scale - 82) <= 2
            and 260 <= (right - left) / scale <= 320
        ):
            continue
        x, y = right - round(41 * scale), (top + bottom) // 2
        hit = gui.WindowFromPoint((x, y))
        if hit and owner(hit) == owner(hwnd) and microphone_shape(x, y, scale):
            return hwnd, x, y
    return None


def click(target):
    hwnd, x, y = target
    if any(user.GetAsyncKeyState(k) & 0x8000 for k in (1, 2, 4, 16, 17, 18, 91, 92)):
        raise OSError("キーまたはマウスボタンが押されています")
    original = gui.GetCursorPos()
    try:
        if not user.SetCursorPos(x, y):
            raise OSError(
                "カーソル移動が拒否されました。前面アプリの権限を確認してください"
            )
        time.sleep(0.12)
        if (
            gui.GetCursorPos() != (x, y)
            or find_mic() != target
            or gui.GetCursorPos() != (x, y)
        ):
            raise OSError("マイクの位置を確認できません")
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
        try:
            time.sleep(0.08)
        finally:
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
        time.sleep(0.15)
    finally:
        if gui.GetCursorPos() == (x, y):
            win32api.SetCursorPos(original)


def activate():
    try:
        target = find_mic()
        if not target:
            raise OSError("Skydive のマイクが見つかりません")
        click(target)
        changes = 0
        for _ in range(18):
            time.sleep(0.1)
            changes = changes + 1 if find_mic() is None else 0
            if changes >= 3:
                return
        raise OSError("Skydive のマイク表示が変わりませんでした")
    except pywintypes.error as error:
        raise OSError("Skydive の表示を確認できません") from error

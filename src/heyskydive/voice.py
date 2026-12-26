"""Locate the idle microphone in the compact Windows Skydive bar."""

import sys
import time

import comtypes.client
import pywintypes
import win32con
import win32gui as gui
import win32process

from .i18n import t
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


def invoke_mic(target):
    # FromPoint returns the WinUI host. Its automation tree exposes the button.
    if not getattr(sys, "frozen", False):
        comtypes.client.GetModule("UIAutomationCore.dll")
    from comtypes.gen import UIAutomationClient as uia

    hwnd, x, y = target
    hit = gui.WindowFromPoint((x, y))
    if not hit or owner(hit) != owner(hwnd):
        raise OSError(t("mic_moved"))
    automation = comtypes.client.CreateObject(
        uia.CUIAutomation, interface=uia.IUIAutomation
    )
    host = automation.ElementFromHandle(hit)
    if not host:
        raise OSError(t("window_unavailable"))
    condition = automation.CreatePropertyCondition(uia.UIA_AutomationIdPropertyId, "Mic")
    button = host.FindFirst(uia.TreeScope_Descendants, condition)
    if not button:
        raise OSError(t("mic_access"))
    if (
        button.CurrentProcessId != owner(hwnd)
        or button.CurrentControlType != uia.UIA_ButtonControlTypeId
        or button.CurrentIsOffscreen
        or not button.CurrentIsEnabled
    ):
        raise OSError(t("mic_hidden"))
    rect = button.CurrentBoundingRectangle
    if not (rect.left <= x < rect.right and rect.top <= y < rect.bottom):
        raise OSError(t("mic_moved"))
    pattern = button.GetCurrentPattern(uia.UIA_InvokePatternId)
    if not pattern:
        raise OSError(t("window_unavailable"))
    invoke = pattern.QueryInterface(uia.IUIAutomationInvokePattern)
    if find_mic() != target:
        raise OSError(t("mic_moved"))
    invoke.Invoke()


def activate():
    try:
        target = find_mic()
        if not target:
            raise OSError(t("mic_hidden"))
        invoke_mic(target)
        changes = 0
        for _ in range(18):
            time.sleep(0.1)
            changes = changes + 1 if find_mic() is None else 0
            if changes >= 3:
                return
        raise OSError(t("mic_unchanged"))
    except (pywintypes.error, comtypes.COMError) as error:
        raise OSError(t("window_unavailable")) from error

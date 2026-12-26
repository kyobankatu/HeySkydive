import ctypes as ct
import subprocess
import sys
import winreg
from ctypes import wintypes as w
from pathlib import Path
from xml.etree import ElementTree

import pywintypes
import win32api
import win32con
import win32event
import win32security
import win32ts
from win32com.client.dynamic import Dispatch
from win32com.shell import shell, shellcon

from .config import Config, keys
from .i18n import set_language, t

user = ct.WinDLL("user32", use_last_error=True)
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
TASK_LOGON_INTERACTIVE_TOKEN = 3
TASK_RUNLEVEL_HIGHEST = 1
TASK_INSTANCES_IGNORE_NEW = 2
TASK_TRIGGER_LOGON = 9
TASK_ACTION_EXEC = 0
TASK_CREATE_OR_UPDATE = 6
FILE_NOT_FOUND = -2147024894


class StartupError(OSError):
    """A sign-in setting could not be applied."""


def current_sid():
    token = win32security.OpenProcessToken(
        win32api.GetCurrentProcess(), win32con.TOKEN_QUERY
    )
    sid, _ = win32security.GetTokenInformation(token, win32security.TokenUser)
    return win32security.ConvertSidToStringSid(sid)


def same_session_user():
    # UAC can start the app with another person's credentials. Check before
    # reading settings, acquiring the microphone or modifying sign-in tasks.
    def session(field):
        return win32ts.WTSQuerySessionInformation(
            win32ts.WTS_CURRENT_SERVER_HANDLE, win32ts.WTS_CURRENT_SESSION, field
        )

    try:
        account = session(win32ts.WTSDomainName) + "\\" + session(win32ts.WTSUserName)
        sid, _, _ = win32security.LookupAccountName(None, account)
        return win32security.ConvertSidToStringSid(sid) == current_sid()
    except pywintypes.error:
        return False


def show_account_error():
    user.MessageBoxW(None, t("account_error"), "HeySkydive", 48)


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
                pass
            user.MessageBoxW(None, t("tray_hint"), "HeySkydive", 64)
        return False
    if win32api.GetLastError() == 183:
        if show:
            win32event.SetEvent(_show)
        return False
    return True


def settings_requested():
    return _show is not None and win32event.WaitForSingleObject(_show, 0) == 0


def logon_definition(service, account, executable):
    task = service.NewTask(0)
    task.Principal.UserId = account
    task.Principal.LogonType = TASK_LOGON_INTERACTIVE_TOKEN
    task.Principal.RunLevel = TASK_RUNLEVEL_HIGHEST
    task.Settings.ExecutionTimeLimit = "PT0S"
    task.Settings.DisallowStartIfOnBatteries = False
    task.Settings.StopIfGoingOnBatteries = False
    task.Settings.MultipleInstances = TASK_INSTANCES_IGNORE_NEW
    task.Triggers.Create(TASK_TRIGGER_LOGON).UserId = account
    action = task.Actions.Create(TASK_ACTION_EXEC)
    action.Path = str(executable)
    action.WorkingDirectory = str(executable.parent)
    action.Arguments = "--background"
    return task


def task_missing(error):
    code = error.excepinfo[5] if error.excepinfo else error.hresult
    return code == FILE_NOT_FOUND


def delete_task(folder, name):
    try:
        folder.DeleteTask(name, 0)
    except pywintypes.com_error as error:
        if not task_missing(error):
            raise


def owned_legacy_task(folder, sid):
    # Earlier builds used only the username. Never remove a namesake's task.
    name = "HeySkydive - " + win32api.GetUserName()
    try:
        task = folder.GetTask(name)
        # The COM property can return an unqualified display name. Registered
        # task XML preserves the actual SID.
        principal = ElementTree.fromstring(task.Xml).findtext(
            ".//{*}Principal/{*}UserId"
        )
    except pywintypes.com_error as error:
        if task_missing(error):
            return None
        raise
    except ElementTree.ParseError as error:
        raise StartupError(t("startup_error")) from error
    if not principal:
        raise StartupError(t("startup_error"))
    return name if principal == sid else None


def scheduled_startup(enabled):
    account = current_sid()
    name = "HeySkydive - " + account
    service = Dispatch("Schedule.Service")
    service.Connect()
    folder = service.GetFolder("\\")
    legacy = owned_legacy_task(folder, account)
    if not enabled:
        if legacy:
            delete_task(folder, legacy)
        delete_task(folder, name)
        return
    # Never schedule a user-writable download or a Python interpreter at high integrity.
    program_files = shell.SHGetFolderPath(0, shellcon.CSIDL_PROGRAM_FILES, 0, 0)
    root = Path(program_files) / "HeySkydive"
    executable = Path(sys.executable).resolve()
    if not executable.is_relative_to(root) or executable.name != "HeySkydive.exe":
        raise OSError(t("startup_error"))
    task = logon_definition(service, account, executable)
    folder.RegisterTaskDefinition(
        name, task, TASK_CREATE_OR_UPDATE, account, None, TASK_LOGON_INTERACTIVE_TOKEN
    )
    if legacy:
        delete_task(folder, legacy)


def startup(enabled):
    try:
        apply_startup(enabled)
    except (OSError, pywintypes.error, pywintypes.com_error) as error:
        raise StartupError(t("startup_error")) from error


def apply_startup(enabled):
    packaged = getattr(sys, "frozen", False)
    if packaged:
        scheduled_startup(enabled)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as key:
        if enabled and not packaged:
            args = [
                str(Path(sys.executable).with_name("pythonw.exe")),
                "-m",
                "heyskydive",
                "--background",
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
        raise OSError(t("shortcut_failed"))
    return True

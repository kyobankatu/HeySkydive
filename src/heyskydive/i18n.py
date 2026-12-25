"""Display language shared by the settings window and application."""

import ctypes
import sys
from typing import Literal

Language = Literal["en", "ja"]
LANGUAGES = ("system", "en", "ja")


def _system_language() -> Language:
    if sys.platform == "win32":
        # PRIMARYLANGID is the low 10 bits of the user's UI LANGID.
        if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x11:
            return "ja"
    return "en"


_language = _system_language()


def set_language(language: str) -> None:
    global _language
    if language == "system":
        _language = _system_language()
    elif language in ("en", "ja"):
        _language = language
    else:
        raise ValueError(t("invalid_config"))


def current_language() -> Language:
    return _language


_MESSAGES = {
    "listening": ("Listening", "待機中"),
    "paused": ("Paused", "一時停止中"),
    "connecting": ("Connecting…", "接続中…"),
    "reconnecting": ("Reconnecting…", "再接続中"),
    "pause": ("Pause", "一時停止"),
    "resume": ("Resume", "再開"),
    "language": ("Language", "表示言語"),
    "system": ("System", "システム"),
    "on_wake": ("When activated", "呼びかけたら"),
    "voice": ("Talk", "音声で話す"),
    "text": ("Type", "文字を入力"),
    "sharing": (
        "During voice chats, Skydive can see your screen and hear your mic.",
        "音声接続中は、Skydive に画面とマイク音声が共有されます。",
    ),
    "shortcut": ("Shortcut", "ショートカット"),
    "engine": ("Wake word engine", "認識エンジン"),
    "microphone": ("Microphone", "マイク"),
    "sensitivity": ("Sensitivity", "認識感度"),
    "low": ("Low", "低"),
    "normal": ("Normal", "標準"),
    "high": ("High", "高"),
    "cooldown": ("Ignore repeats for", "次の検知まで"),
    "seconds": ("seconds", "秒"),
    "sound": (
        "Play a sound when HeySkydive responds",
        "呼びかけに反応したら確認音を鳴らす",
    ),
    "startup": ("Start when I sign in to Windows", "Windows ログイン時に自動起動する"),
    "save": ("Save", "保存"),
    "cancel": ("Cancel", "キャンセル"),
    "mic_error": ("Couldn’t list microphones", "マイクを取得できません"),
    "default_mic": ("Windows default", "Windows の既定"),
    "missing_mic": ("Disconnected microphone", "未接続のマイク"),
    "invalid_delay": (
        "Enter a wait time between 1 and 120 seconds.",
        "次の検知までの時間は 1〜120 秒で指定してください。",
    ),
    "save_error": ("Couldn’t save settings", "設定を保存できません"),
    "invalid_shortcut": (
        "Try a shortcut like Ctrl+Shift+Space or Alt+F8.",
        "例 Ctrl+Shift+Space / Alt+F8",
    ),
    "invalid_config": ("Invalid settings.", "設定値が範囲外です"),
}


def t(key: str) -> str:
    en, ja = _MESSAGES[key]
    return ja if _language == "ja" else en

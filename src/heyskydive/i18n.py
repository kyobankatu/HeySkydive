"""Display language shared by the settings window and application."""

import ctypes
import sys
from typing import Literal

Language = Literal["en", "ja"]
LANGUAGES = ("en", "ja")


def system_language() -> Language:
    if sys.platform == "win32":
        # PRIMARYLANGID is the low 10 bits of the user's UI LANGID.
        if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x11:
            return "ja"
    return "en"


_language = system_language()


def set_language(language: str) -> None:
    global _language
    if language in LANGUAGES:
        _language = language
    else:
        raise ValueError(t("invalid_config"))


def current_language() -> Language:
    return _language


_MESSAGES = {
    "open_settings": ("Open settings", "設定を開く"),
    "quit": ("Quit", "終了"),
    "config_error": ("Couldn’t load settings", "設定を読み込めません"),
    "config_recover": (
        "Listening is paused. Review and save your settings, then select Resume.",
        "待機を一時停止しました。設定を確認して保存し、再開してください。",
    ),
    "missing_recognizer": (
        "English speech recognition is unavailable. Reinstall the app or run tools/fetch_english.py from source, then resume.",
        "英語の音声認識が利用できません。アプリを再インストールするか、ソース版では tools/fetch_english.py を実行して再開してください。",
    ),
    "audio_retry": (
        "Can’t start listening. Check the microphone and its permissions. Retrying…",
        "マイクとアクセス許可を確認してください。再接続を試みています。",
    ),
    "tray_hint": (
        "Open settings from the microphone icon in the notification area.",
        "通知領域のマイクから設定を開いてください。",
    ),
    "shortcut_failed": (
        "Couldn’t send the shortcut.",
        "ショートカットを送信できませんでした。",
    ),
    "mic_moved": (
        "The Skydive microphone moved. Try again.",
        "マイクの位置を確認できません。もう一度お試しください。",
    ),
    "mic_hidden": (
        "Make sure the Skydive microphone is visible.",
        "Skydive のマイクが表示されているか確認してください。",
    ),
    "mic_unchanged": (
        "The Skydive microphone didn’t respond.",
        "Skydive のマイク表示が変わりませんでした。",
    ),
    "window_unavailable": (
        "Can’t operate the Skydive microphone. Check app permissions.",
        "Skydive のマイクを操作できません。アプリの権限を確認してください。",
    ),
    "listening": ("Listening", "待機中"),
    "paused": ("Paused", "一時停止中"),
    "connecting": ("Connecting…", "接続中…"),
    "reconnecting": ("Reconnecting…", "再接続中"),
    "pause": ("Pause", "一時停止"),
    "resume": ("Resume", "再開"),
    "language": ("Language", "表示言語"),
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
    "startup_error": (
        "Couldn’t change sign-in launch. Check Task Scheduler and administrator permissions, then save again.",
        "自動起動を変更できません。タスク スケジューラと管理者権限を確認し、保存し直してください。",
    ),
    "account_error": (
        "HeySkydive needs the signed-in administrator’s approval. Sign in to Windows as an administrator and launch again.",
        "ログイン中のユーザーと管理者アカウントを一致させてください。管理者として Windows にログインし、起動し直してください。",
    ),
    "mic_access": (
        "Can’t access the visible microphone. Check Skydive’s compact bar, display scaling and app permissions.",
        "表示中のマイクを操作できません。Skydive のバー表示、画面の拡大率、アプリの権限を確認してください。",
    ),
    "save": ("Save", "保存"),
    "cancel": ("Cancel", "キャンセル"),
    "mic_help": (
        "Check microphone access and try again.",
        "マイクのアクセス許可を確認し、もう一度お試しください。",
    ),
    "save_help": (
        "Check your settings and write permissions, then try again.",
        "設定内容と書き込み権限を確認し、もう一度お試しください。",
    ),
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

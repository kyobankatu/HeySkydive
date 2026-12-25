# HeySkydive

[日本語の使い方](README.ja.md) · [Download for Windows](https://github.com/kyobankatu/HeySkydive/releases/latest)

Say **Hey Skydive** to send a global keyboard shortcut from the Windows system tray. This unofficial utility uses local Japanese Windows speech recognition. Skydive must already be running with its shortcut enabled.

### Voice mode (opt-in)

The default shortcut opens text input. To start a voice session, keep the compact Skydive microphone visible and enable 音声モードを開始 in settings (`HeySkydive.exe --settings`). This mode checks a small patch around the microphone in memory, moves the pointer and clicks it instead of sending keys. The chime indicates a UI change. Display scaling, pointer capture and Windows privilege differences can prevent activation.

**Even an accidental activation can let Skydive see your screen, hear your microphone and operate your computer.** Click the waveform in Skydive to disconnect. Pausing HeySkydive only stops the local listener. See the [Skydive guide](https://learn.chatgpt.com/docs/features/skydive?site_locale=en).

Reopen settings after saving to see the most recent recognition decision and click result. The voice test button (音声接続をテスト) starts a real session without waiting for speech. Some SAPI engines do not report microphone levels.

### Shortcut setup

1. Check that **Ctrl + Shift + Space** brings up Skydive. If you use a different shortcut, start with `HeySkydive.exe --paused` and configure it first.
2. Run the unsigned x64 executable on Windows 11 with Japanese desktop SAPI recognition and microphone access enabled.
3. Say “ヘイ スカイダイブ” and pause briefly. A teal microphone means listening. Right-click the tray icon for settings (設定を開く), pause (一時停止), resume (再開) or exit (終了).

The Japanese settings window controls input device, sensitivity, cooldown, shortcut, sound and optional sign-in launch. Recognition can trigger on similar speech. The shortcut is system-wide, so another application could receive it. The chime confirms input injection only. Pause during sensitive conversations.

## Privacy

The listener processes audio in memory without writing recordings, sending audio or reporting telemetry. Pausing stops the listener. Preferences including the device ID are local to `%APPDATA%\HeySkydive\config.json`. Opening GitHub launches the browser. Skydive handles its own audio and network connections separately.

## Development

Use Windows x64, Python 3.12 with Tk and PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest -q
python -m heyskydive --paused
.\build.ps1
```

The executable uses SAPI. [Experimental openWakeWord training](docs/model-training.md) is available from source. See [architecture and checks](docs/architecture.md). Project code is [MIT licensed](LICENSE). Third-party software and models retain their own licenses.

The release includes Notices.zip with license texts and the source of pystray (LGPLv3+). You can edit that library in the virtual environment and rebuild with the steps above.

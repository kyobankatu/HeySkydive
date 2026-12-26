# HeySkydive

[日本語ガイド](README.ja.md) · [Windows releases](https://github.com/kyobankatu/HeySkydive/releases)

Say **Hey Skydive** to open Skydive's text input or start a voice session. HeySkydive is an unofficial Windows tray app that listens locally. Start Skydive first.

> This guide describes the development version for `main`. [Release v0.1.0](https://github.com/kyobankatu/HeySkydive/releases/tag/v0.1.0) uses Japanese desktop speech recognition, has a Japanese interface and sends a shortcut only. Follow the [v0.1.0 instructions](https://github.com/kyobankatu/HeySkydive/blob/v0.1.0/README.md) for that download.

## Set up the development version

Sign in to Windows with an administrator account. Approving the prompt with another account’s credentials stops startup before HeySkydive opens settings or the microphone. This protects each user’s sign-in preferences.

Double-click **HeySkydive.exe** and approve the Windows administrator prompt. No compatibility settings are needed. The app needs elevated access to operate Skydive's microphone. Canceling the prompt stops launch. Verify the unsigned download before approval. Each new build installs its runtime under `%ProgramFiles%\HeySkydive`. Exit the old tray app before starting an update.

1. On Windows 11 x64, allow desktop apps to use the microphone. The standard executable includes support for both Windows SAPI and Vosk, plus the Vosk English model (`vosk-model-small-en-us-0.15`). It prefers US English desktop SAPI, then another installed English desktop recognizer. If neither is available, it uses Vosk automatically. You can skip the Windows English language pack even if Speech installation failed with `0x800f081f`.
2. Check that **Ctrl + Shift + Space** opens text input in Skydive. If you use another shortcut, start with `.\HeySkydive.exe --paused`, set the matching shortcut, save and resume.
3. Run the unsigned [development build](#development). A normal launch opens settings and starts listening. When the tray microphone turns teal, say **Hey Skydive** in English and pause briefly.

On first launch, HeySkydive selects Japanese if Windows uses Japanese and English otherwise. To change it, choose **English** or **日本語** from the **Language** dropdown and save. Your choice stays in effect when the Windows language changes. The wake phrase is always **Hey Skydive** in English.

## Choose what happens when you speak

Under **When activated** (呼びかけたら), **Type** (文字を入力) is the default. It sends a global shortcut. Another app can receive it. The chime confirms that Windows accepted the keystrokes. Check Skydive to see whether the input opened.

**Talk (音声で話す) is opt-in and automatically clicks Skydive's microphone. Even a false trigger can share your screen and microphone audio with Skydive and let it operate your computer.** Click the waveform in Skydive to disconnect. Pausing HeySkydive leaves an existing session connected. See the [Skydive guide](https://learn.chatgpt.com/docs/features/skydive?site_locale=en).

Keep the microphone visible on Skydive's compact bar, select **Talk** under **When activated** and save. HeySkydive checks a small area around the button in memory and invokes it through Windows UI Automation. You can keep moving the mouse. The chime indicates a visual change only. If activation fails, check that the bar is visible and idle. Display scaling, UI changes and differences in app privileges can interfere.

## Tray and settings

Close settings to keep listening in the tray. Launch again to reopen settings or right-click the tray icon to open settings, pause, resume or exit. Pause releases the microphone. Similar speech or video playback may trigger detection, so pause during sensitive conversations.

| Setting | How to use it |
| --- | --- |
| Microphone | Choose the default input or a specific device. If listening stops, check the device and permissions. |
| Sensitivity | Lower it to reduce false triggers or raise it for missed phrases. |
| Ignore repeats for | Ignore further detections for 1–120 seconds after a trigger. The default is 5 seconds. |
| Shortcut | Combine Ctrl, Alt or Shift with a letter, Space or F1–F12. |
| Play a sound when HeySkydive responds | Enable a Windows system sound for feedback. |
| Start when I sign in to Windows | Off by default. The packaged app registers a highest-privilege Task Scheduler task for your interactive sign-in. It runs the installed copy without another prompt. |

To uninstall, disable sign-in launch, save, exit from the tray and delete the downloaded executable. If no other account uses the app, remove the HeySkydive folder under Program Files as administrator. You can also remove the settings folder.

## Privacy

Wake phrase recognition always runs offline. The listener processes audio in memory without writing recordings, sending audio or reporting telemetry. Pausing stops the listener. Preferences including the device ID are local to `%APPDATA%\HeySkydive\config.json`. Skydive handles screen sharing, session audio and network connections separately.

## Development

Use Windows x64, Python 3.12 with Tk and PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest -q
.\build.ps1
```

**Executable** — `.\build.ps1` uses the Windows .NET Framework 4.x C# compiler and runs `python tools/fetch_english.py` to verify the model and download it if needed. Run `dist\HeySkydive.exe` after the build. The app never downloads a model at startup.

**From source** — After installing dependencies, skip the build. If you have no English desktop SAPI recognizer, run `python tools/fetch_english.py` once before the first launch. Then run `python -m heyskydive --paused` and resume when ready.

[Experimental openWakeWord training](docs/model-training.md) is available from source only. Retrain the classifier in English before use. See [architecture and checks](docs/architecture.md). Project code is [MIT licensed](LICENSE). Third-party software and models retain their own licenses.

The release includes Notices.zip with license texts and the source of pystray (LGPLv3+). You can edit that library in the virtual environment and rebuild with the steps above.

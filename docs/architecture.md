# Architecture and verification

[English guide](../README.md) · [Japanese guide](../README.ja.md)

This document covers development on `main`. The [v0.1.0 release](https://github.com/kyobankatu/HeySkydive/releases/tag/v0.1.0) uses Japanese SAPI and supports shortcut activation only.

## From speech to action

1. Tk owns the settings window and event loop. First launch and migration of legacy settings resolve the Windows display language once and persist Japanese (`ja`) or English (`en`). The dropdown changes only the interface language.
2. The listener selects US English desktop SAPI first, then any other installed English desktop SAPI recognizer. If no English recognizer is installed, it uses Vosk with `vosk-model-small-en-us-0.15`, even on systems with Japanese SAPI. Both paths recognize **Hey Skydive** offline.
3. On the SAPI path, the listening thread owns the in-process recognizer and its COM objects. The command grammar targets the English wake phrase. Minimum engine confidence is 0.92 at low sensitivity, 0.85 at normal and 0.75 at high. When the numeric score is unavailable, the listener uses SAPI's three-level rating.
4. The listener and pystray queue events for Tk. Tk discards events from retired listeners. Saving settings or resuming waits for the previous listener to exit before opening another input. A monotonic clock enforces the cooldown.
5. Under **When activated**, **Type** sends the global shortcut unless a modifier key is held. **Talk** inspects a small region around the compact Skydive microphone and invokes the visible, enabled Mic button through Windows UI Automation after checking process ownership and bounds. If the control is unavailable, activation stops without sending mouse input. A change in the button's appearance triggers feedback. It does not confirm a connection.

**A voice activation can share the screen and microphone audio with Skydive and allow computer control.** Pausing the listener releases its microphone input. Disconnect an active session separately using the waveform in Skydive.

## Windows launch

Packaged startup compares the process SID with the interactive session owner before opening settings or the microphone. A different administrator account cannot configure sign-in on the user's behalf. Task names include the SID. Migration removes a username-based task only when its registered principal SID matches.

The download and the installed executable both request administrator privileges. The .NET Framework launcher publishes the embedded PyInstaller directory under Program Files, keyed by the payload digest. It forwards only the supported startup flags. A new build leaves earlier directories untouched while they may still be in use.

The optional interactive logon task targets the installed executable with `--background` and the highest run level for the current account. Manual launches migrate an enabled legacy Run entry. Disabling startup removes the task. Source runs retain the development Run entry and never register an elevated interpreter.

## Model preparation

`.\build.ps1` runs `python tools/fetch_english.py` to verify the English model and download it if needed. The standard executable packages both recognition paths and the Vosk model. Windows supplies any installed SAPI recognizers. No Windows English language pack or runtime download is required.

When running from source without English SAPI, run `python tools/fetch_english.py` once before starting the app. The listener never fetches a model or sends audio over the network.

## Windows checks

Use the [development environment](../README.md#development). Run `python -m pytest -q` and `.\build.ps1`. The default tests use no live microphone or real keystrokes. CI skips the optional speech integration tests.

For synthetic recognition tests, use an English synthesis voice. The tests use English desktop SAPI when installed and otherwise use the local Vosk model. Run these commands in a fresh PowerShell session with the virtual environment active.

```powershell
$env:HEY_SAPI_TEST = "1"
python -m pytest -p no:faulthandler -q
Remove-Item Env:HEY_SAPI_TEST
python tools/probe.py
```

Windows speech synthesis can raise handled exceptions that faulthandler reports, so the optional test command disables it for that run. The probe prints recognition results from in-memory speech. The separate `python tools/hotkey_test.py` check temporarily registers and sends **Ctrl + Alt + Shift + F12** to verify Windows delivery. Neither tool ships in the executable.

### Manual checks

- Test first launch on English and Japanese Windows. Save each language, reopen settings and verify that the same English phrase works throughout.
- Verify that US English takes precedence, then test with only a different English recognizer. Confirm that both configurations use SAPI even when the Vosk model is present.
- On a machine without English SAPI, copy only `dist\HeySkydive.exe` to an empty folder and start it offline. Verify that Vosk recognizes the phrase without a separate model folder or English language pack. Include a system with only Japanese SAPI.
- On the same configuration, prepare the model once in a source checkout, then run `python -m heyskydive --paused` offline. Resume and verify the same phrase works.
- Check manual and sign-in launch, repeated triggers within the **Ignore repeats for** interval, pause and resume, and device removal and reconnection.
- In a private test session, verify the default shortcut and opt-in microphone click separately. Disconnect in Skydive after testing.

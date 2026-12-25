# Architecture and verification

[English guide](../README.md) · [Japanese guide](../README.ja.md)

This document covers development on `main`. The [v0.1.0 release](https://github.com/kyobankatu/HeySkydive/releases/tag/v0.1.0) uses Japanese SAPI and supports shortcut activation only.

## From speech to action

1. Tk owns the settings window and event loop. **System** follows the Windows display language by default. Users can override it with **English** (`en`) or **日本語** (`ja`). This selection affects the interface only.
2. The listening thread owns the in-process SAPI recognizer and its COM objects. Prefer English (United States) desktop SAPI, then use another installed English desktop recognizer if available. If none is available, show an explicit error and pause. Never substitute Japanese SAPI. Installing the English (United States) Speech feature is the recommended setup.
3. The command grammar matches **Hey Skydive** in English and rejects similar phrases. Minimum engine confidence is 0.92 at low sensitivity, 0.85 at normal and 0.75 at high. When the numeric score is unavailable, the listener uses SAPI's three-level rating.
4. The listener and pystray queue events for Tk. Tk discards events from retired listeners. Saving settings or resuming waits for the previous listener to exit before opening another input. A monotonic clock enforces the cooldown.
5. **Type** sends the global shortcut unless a modifier key is held. **Talk** inspects a small region around the compact Skydive microphone and clicks the button automatically. A change in the button's appearance triggers feedback. It does not confirm a connection.

**A voice activation can share the screen and microphone audio with Skydive and allow computer control.** Pausing the listener releases its microphone input. Disconnect an active session separately using the waveform in Skydive.

## Windows checks

Use the [development environment](../README.md#development). Run `python -m pytest -q` and `.\build.ps1`. The default tests use no live microphone or real keystrokes. CI skips the optional speech integration tests.

For synthetic recognition tests, use English (US) desktop SAPI and an English synthesis voice. Run these commands in a fresh PowerShell session with the virtual environment active.

```powershell
$env:HEY_SAPI_TEST = "1"
python -m pytest -p no:faulthandler -q
Remove-Item Env:HEY_SAPI_TEST
python tools/probe.py
```

Windows speech synthesis can raise handled exceptions that faulthandler reports, so the optional test command disables it for that run. The probe prints recognition results from in-memory speech. The separate `python tools/hotkey_test.py` check temporarily registers and sends **Ctrl + Alt + Shift + F12** to verify Windows delivery. Neither tool ships in the executable.

### Manual checks

- Test **System** on English and Japanese Windows. Save each override, reopen settings and switch back to **System**. Verify that only the interface changes and the same English phrase works throughout.
- Verify that US English takes precedence, then test with only a different English recognizer. With no English recognizer, verify an error and a paused listener even when Japanese SAPI is available.
- Check manual and sign-in launch, repeated triggers during cooldown, pause and resume, and device removal and reconnection.
- In a private test session, verify the default shortcut and opt-in microphone click separately. Disconnect in Skydive after testing.

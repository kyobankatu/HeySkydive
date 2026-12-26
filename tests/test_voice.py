from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from heyskydive import voice
from heyskydive.config import Config


def test_voice_is_explicit():
    assert not Config().voice_mode
    with pytest.raises(ValueError):
        Config(voice_mode="false")


def test_no_click_without_mic(monkeypatch):
    monkeypatch.setattr(voice, "find_mic", lambda: None)
    monkeypatch.setattr(
        voice, "invoke_mic", lambda target: pytest.fail("unexpected click")
    )
    with pytest.raises(OSError):
        voice.activate()


def test_voice_requires_transition(monkeypatch):
    target = (123, 45, 67)
    clicks = []
    monkeypatch.setattr(voice, "find_mic", lambda: target)
    monkeypatch.setattr(voice, "invoke_mic", clicks.append)
    monkeypatch.setattr(voice.time, "sleep", lambda _: None)
    with pytest.raises(OSError):
        voice.activate()
    assert clicks == [target]
    monkeypatch.setattr(voice, "find_mic", lambda: target if len(clicks) == 1 else None)
    voice.activate()
    assert clicks == [target, target]


@pytest.fixture
def mic(monkeypatch):
    uia = voice.comtypes.client.GetModule("UIAutomationCore.dll")
    automation = Mock()
    monkeypatch.setattr(
        voice.comtypes.client, "CreateObject", lambda *a, **k: automation
    )
    target = (123, -45, 67)
    monkeypatch.setattr(voice.gui, "WindowFromPoint", lambda pos: 456)
    monkeypatch.setattr(voice, "owner", lambda hwnd: 42)
    monkeypatch.setattr(voice, "find_mic", lambda: target)
    host = automation.ElementFromHandle.return_value
    button = host.FindFirst.return_value
    button.CurrentProcessId = 42
    button.CurrentControlType = uia.UIA_ButtonControlTypeId
    button.CurrentIsEnabled = True
    button.CurrentIsOffscreen = False
    button.CurrentBoundingRectangle = SimpleNamespace(
        left=-55, right=-35, top=57, bottom=77
    )
    pattern, action = Mock(), Mock()
    button.GetCurrentPattern.return_value = pattern
    pattern.QueryInterface.return_value = action
    return target, automation, button, action, uia


def test_invoke_without_pointer(monkeypatch, mic):
    target, automation, button, action, uia = mic

    def unexpected(*args):
        pytest.fail("Unexpected pointer or keyboard access")

    monkeypatch.setattr(voice.gui, "GetCursorPos", unexpected)
    monkeypatch.setattr(voice.user, "SetCursorPos", unexpected)
    monkeypatch.setattr(voice.user, "GetAsyncKeyState", unexpected)
    voice.invoke_mic(target)
    automation.ElementFromHandle.assert_called_once_with(456)
    automation.CreatePropertyCondition.assert_called_once_with(
        uia.UIA_AutomationIdPropertyId, "Mic"
    )
    button.GetCurrentPattern.assert_called_once_with(uia.UIA_InvokePatternId)
    action.Invoke.assert_called_once_with()


def test_visible_mic_without_automation_access(mic):
    target, automation, _, action, _ = mic
    automation.ElementFromHandle.return_value.FindFirst.return_value = None
    with pytest.raises(OSError) as caught:
        voice.invoke_mic(target)
    assert str(caught.value) == voice.t("mic_access")
    action.Invoke.assert_not_called()


def test_wrong_window_is_rejected_before_automation(monkeypatch, mic):
    target, automation, _, action, _ = mic
    monkeypatch.setattr(voice, "owner", lambda hwnd: hwnd)
    with pytest.raises(OSError):
        voice.invoke_mic(target)
    automation.ElementFromHandle.assert_not_called()
    action.Invoke.assert_not_called()


@pytest.mark.parametrize(
    "change", ["owner", "disabled", "hidden", "bounds", "moved", "unsupported"]
)
def test_reject_invalid_mic(monkeypatch, mic, change):
    target, _, button, action, _ = mic
    if change == "owner":
        button.CurrentProcessId = 43
    elif change == "disabled":
        button.CurrentIsEnabled = False
    elif change == "hidden":
        button.CurrentIsOffscreen = True
    elif change == "bounds":
        button.CurrentBoundingRectangle.left = 10
    elif change == "moved":
        monkeypatch.setattr(voice, "find_mic", lambda: None)
    else:
        button.GetCurrentPattern.return_value = None
    with pytest.raises(OSError):
        voice.invoke_mic(target)
    action.Invoke.assert_not_called()

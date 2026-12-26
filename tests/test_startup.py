from pathlib import Path
from unittest.mock import Mock
from xml.etree import ElementTree

import pywintypes
import pytest

from heyskydive import __main__, windows


def test_launcher_manifest():
    manifest = ElementTree.parse("tools/launcher.manifest")
    level = manifest.find(".//{*}requestedExecutionLevel")
    assert level.get("level") == "requireAdministrator"
    assert level.get("uiAccess") == "false"


@pytest.fixture
def scheduler(monkeypatch, tmp_path):
    service = Mock()
    service.GetFolder.return_value.GetTask.side_effect = pywintypes.com_error(
        -2147024894, "missing", None, None
    )
    monkeypatch.setattr(windows, "Dispatch", lambda _: service)
    monkeypatch.setattr(windows.shell, "SHGetFolderPath", lambda *_: str(tmp_path))
    return service


def test_sign_in_runs_installed_copy_only(scheduler, tmp_path, monkeypatch):
    exe = tmp_path / "HeySkydive" / "version" / "HeySkydive" / "HeySkydive.exe"
    monkeypatch.setattr(windows.sys, "executable", str(exe))
    windows.scheduled_startup(True)
    definition = scheduler.NewTask.return_value
    assert definition.Principal.RunLevel == 1
    assert definition.Principal.LogonType == 3
    assert definition.Settings.ExecutionTimeLimit == "PT0S"
    definition.Triggers.Create.assert_called_once_with(9)
    assert definition.Triggers.Create.return_value.UserId == definition.Principal.UserId
    action = definition.Actions.Create.return_value
    assert Path(action.Path) == exe
    assert action.Arguments == "--background"
    register = scheduler.GetFolder.return_value.RegisterTaskDefinition
    register.assert_called_once()
    assert register.call_args.args[0] == "HeySkydive - " + windows.current_sid()
    assert register.call_args.args[3] == windows.current_sid()


def test_reject_scheduling_download(scheduler, tmp_path, monkeypatch):
    monkeypatch.setattr(
        windows.sys, "executable", str(tmp_path / "Downloads/HeySkydive.exe")
    )
    with pytest.raises(OSError):
        windows.scheduled_startup(True)
    scheduler.GetFolder.return_value.RegisterTaskDefinition.assert_not_called()


def test_disable_ignores_only_missing_task(scheduler):
    delete = scheduler.GetFolder.return_value.DeleteTask
    delete.side_effect = pywintypes.com_error(
        -2147352567, "failure", (0, None, None, None, 0, -2147024894), None
    )
    windows.scheduled_startup(False)
    delete.side_effect = pywintypes.com_error(-2147024891, "access denied", None, None)
    with pytest.raises(pywintypes.com_error):
        windows.scheduled_startup(False)


@pytest.mark.parametrize("owner", ["S-1-5-21-100", "S-1-5-21-200"])
def test_legacy_task_must_belong_to_this_account(scheduler, owner):
    folder = scheduler.GetFolder.return_value
    folder.GetTask.side_effect = None
    folder.GetTask.return_value.Xml = (
        f'<Task xmlns="urn:test"><Principal><UserId>{owner}</UserId></Principal></Task>'
    )
    legacy = windows.owned_legacy_task(folder, "S-1-5-21-100")
    assert bool(legacy) == (owner == "S-1-5-21-100")


@pytest.mark.parametrize("problem", ["denied", "malformed", "no_principal"])
def test_unverified_legacy_task_blocks_changes(scheduler, monkeypatch, problem):
    monkeypatch.setattr(windows.sys, "frozen", True, raising=False)
    folder = scheduler.GetFolder.return_value
    folder.GetTask.side_effect = (
        pywintypes.com_error(-2147024891, "denied", None, None)
        if problem == "denied"
        else None
    )
    folder.GetTask.return_value.Xml = "<Task" if problem == "malformed" else "<Task/>"
    with pytest.raises(windows.StartupError):
        windows.startup(False)
    folder.DeleteTask.assert_not_called()
    folder.RegisterTaskDefinition.assert_not_called()


def test_alternate_admin_stops_before_app_initialization(monkeypatch):
    monkeypatch.setattr(windows.sys, "frozen", True, raising=False)
    monkeypatch.setattr(windows.sys, "argv", ["HeySkydive.exe"])
    monkeypatch.setattr(windows, "current_sid", lambda: "different")
    monkeypatch.setattr(
        windows.win32ts, "WTSQuerySessionInformation", lambda *_: "test"
    )
    monkeypatch.setattr(
        windows.win32security, "LookupAccountName", lambda *_: (1, "", 1)
    )
    monkeypatch.setattr(
        windows.win32security, "ConvertSidToStringSid", lambda _: "session"
    )
    warning = Mock()
    monkeypatch.setattr(windows, "show_account_error", warning)
    monkeypatch.setattr(
        windows, "single_instance", lambda _: pytest.fail("unexpected launch")
    )
    assert __main__.main() == 1
    warning.assert_called_once()


@pytest.mark.parametrize("enabled", [True, False])
def test_scheduler_error_has_specific_guidance(scheduler, monkeypatch, enabled):
    monkeypatch.setattr(windows.sys, "frozen", True, raising=False)
    scheduler.Connect.side_effect = pywintypes.com_error(
        -2147024891, "denied", None, None
    )
    with pytest.raises(windows.StartupError) as exc:
        windows.startup(enabled)
    assert str(exc.value) == windows.t("startup_error")

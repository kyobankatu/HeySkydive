from pathlib import Path
from unittest.mock import Mock
from xml.etree import ElementTree

import pywintypes
import pytest

from heyskydive import windows


def test_launcher_manifest():
    manifest = ElementTree.parse("tools/launcher.manifest")
    level = manifest.find(".//{*}requestedExecutionLevel")
    assert level.get("level") == "requireAdministrator"
    assert level.get("uiAccess") == "false"


@pytest.fixture
def scheduler(monkeypatch, tmp_path):
    service = Mock()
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
    scheduler.GetFolder.return_value.RegisterTaskDefinition.assert_called_once()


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

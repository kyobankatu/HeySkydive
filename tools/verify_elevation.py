"""Check both compiled manifests without executing the application."""

import sys
from pathlib import Path
from xml.etree import ElementTree

import win32api
import win32con


def verify(path):
    module = win32api.LoadLibraryEx(
        str(Path(path).resolve()), 0, win32con.LOAD_LIBRARY_AS_DATAFILE
    )
    try:
        manifest = ElementTree.fromstring(win32api.LoadResource(module, 24, 1))
    finally:
        win32api.FreeLibrary(module)
    level = manifest.find(".//{*}requestedExecutionLevel")
    if (
        level is None
        or level.get("level") != "requireAdministrator"
        or level.get("uiAccess") != "false"
    ):
        raise ValueError(f"Unexpected execution level in {path}")


if __name__ == "__main__":
    for executable in sys.argv[1:]:
        verify(executable)

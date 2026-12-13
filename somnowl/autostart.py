"""Opt-in 'start with Windows' via the per-user Run key. No-op elsewhere."""

from __future__ import annotations

import sys
from pathlib import Path

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APPROVED_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
NAME = "Somnowl"


def command() -> str:
    if getattr(sys, "frozen", False):  # PyInstaller build
        return f'"{sys.executable}"'
    exe = Path(sys.executable)
    pyw = exe.with_name("pythonw.exe")  # no console window at login
    root = Path(__file__).resolve().parent.parent  # a source checkout isn't on sys.path at login
    return (f'"{pyw if pyw.exists() else exe}" -c "import sys, runpy; sys.path.insert(0, sys.argv.pop(1)); '
            f'runpy.run_module(\'somnowl\', run_name=\'__main__\')" "{root}"')


def is_enabled() -> bool:
    """What Windows will actually do at login: the Run value exists and Task Manager
    hasn't disabled it (it sets an odd first byte under StartupApproved instead of deleting)."""
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, NAME)
    except OSError:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPROVED_KEY) as key:
            flag = winreg.QueryValueEx(key, NAME)[0]
        return not (isinstance(flag, bytes) and flag and flag[0] & 1)
    except OSError:
        return True  # never touched in Task Manager


def set_enabled(enabled: bool) -> None:
    if sys.platform != "win32":
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, command())
            try:  # ticking the box overrides an earlier "Disable" in Task Manager
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPROVED_KEY, 0, winreg.KEY_SET_VALUE) as ok:
                    winreg.DeleteValue(ok, NAME)
            except OSError:
                pass
        else:
            try:
                winreg.DeleteValue(key, NAME)
            except FileNotFoundError:
                pass

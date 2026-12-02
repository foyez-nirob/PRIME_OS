"""Runtime path and resource location resolution for PRIME OS.

Handles resolving resource paths across standard development mode and
PyInstaller standalone bundle mode (sys._MEIPASS). Also provides user-writable
application data directories outside read-only application bundles.
"""

import os
import sys
from pathlib import Path


def get_base_dir() -> Path:
    """Return base directory for application resources."""
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def get_resource_path(relative_path: str) -> Path:
    """Return absolute path to a bundled or development resource."""
    return get_base_dir() / relative_path


def get_user_data_dir() -> Path:
    """Return user-writable application data directory outside app bundles."""
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "PRIME_OS"
    elif sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) / "PRIME_OS" if appdata else Path.home() / "AppData" / "Roaming" / "PRIME_OS"
    else:
        xdg_data = os.environ.get("XDG_DATA_HOME")
        base = Path(xdg_data) / "PRIME_OS" if xdg_data else Path.home() / ".local" / "share" / "PRIME_OS"

    base.mkdir(parents=True, exist_ok=True)
    return base

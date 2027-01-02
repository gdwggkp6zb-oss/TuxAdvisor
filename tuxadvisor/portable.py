"""Portable runtime helpers; never install dependencies or alter system settings."""
import os
from pathlib import Path
import platform
import subprocess
import sys
import webbrowser


def system_env(environ=None, frozen=None):
    """Undo PyInstaller's Linux library search path for native tools."""
    env = dict(os.environ if environ is None else environ)
    if frozen is None:
        frozen = getattr(sys, "frozen", False) and platform.system() == "Linux"
    if frozen:
        original = env.pop("LD_LIBRARY_PATH_ORIG", None)
        if original is None:
            env.pop("LD_LIBRARY_PATH", None)
        else:
            env["LD_LIBRARY_PATH"] = original
    return env


def portable_root():
    if not getattr(sys, "frozen", False):
        return None
    explicit = os.environ.get("TUXADVISOR_PORTABLE_ROOT")
    root = Path(explicit).resolve() if explicit else Path(sys.executable).resolve().parent.parent
    # Recognize the portable layout, not arbitrary working directories.
    if (root / "Rapports").is_dir() and (root / "ISO").is_dir():
        return root
    return None


def initial_directory(name):
    root = portable_root()
    if name not in ("Rapports", "ISO") or root is None:
        return {}
    return {"initialdir": str(root / name)}


def open_browser(url, fallback=webbrowser.open):
    if getattr(sys, "frozen", False) and platform.system() == "Linux":
        # Launch the system's browser outside the bundled library environment.
        subprocess.Popen(["xdg-open", url], env=system_env(),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    return fallback(url)

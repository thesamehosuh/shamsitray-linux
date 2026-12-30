"""
XDG Autostart Access
--------------------

Autostart on Linux follows the Freedesktop Desktop Application Autostart
Specification: a ``.desktop`` entry in ``$XDG_CONFIG_HOME/autostart/``
(defaulting to ``~/.config/autostart/``). This works across GNOME, KDE Plasma,
XFCE, Cinnamon, MATE, LXQt, Budgie, and COSMIC.

Contract used by the controller (mirrors the original backend interface so
policy and tests stay identical):

- ``read()``   -> the stored ``Exec=`` command, or None when absent/hidden/unreadable
- ``write()``  -> True when the ``.desktop`` file now holds the given ``Exec=`` command
- ``delete()`` -> True when the ``.desktop`` file is absent afterwards
"""
import os
from pathlib import Path
from typing import Optional

from config import APP_CONFIG
from utils.logger import setup_logging

logger = setup_logging(__name__)


def autostart_dir() -> Path:
    """Resolve the user's XDG autostart directory."""
    xdg_config = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(xdg_config) if xdg_config else (Path.home() / ".config")
    return base / "autostart"


def _desktop_filename(entry_name: str) -> str:
    """Normalize an entry name to a safe ``.desktop`` filename."""
    clean = str(entry_name or APP_CONFIG.AUTOSTART_RUN_VALUE_NAME).strip()
    if clean.endswith(".desktop"):
        return clean
    slug = clean.lower().replace(" ", "-")
    return f"{slug}.desktop"


class XdgAutostart:
    """Per-user XDG autostart ``.desktop`` file backend."""

    def __init__(self, value_name: Optional[str] = None,
                 directory: Optional[Path] = None):
        self.value_name = (
            value_name if value_name is not None
            else APP_CONFIG.AUTOSTART_RUN_VALUE_NAME
        )
        self._directory = Path(directory) if directory is not None else None

    @property
    def entry_path(self) -> Path:
        base = self._directory if self._directory is not None else autostart_dir()
        return base / _desktop_filename(self.value_name)

    def read(self) -> Optional[str]:
        """Return the ``Exec=`` value from the autostart file, or None."""
        path = self.entry_path
        if not path.is_file():
            return None
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as e:
            logger.warning(f"Could not read autostart entry {path}: {e}")
            return None
        exec_value: Optional[str] = None
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or line.startswith("["):
                continue
            if line.startswith("Hidden=") and line.split("=", 1)[1].strip().lower() == "true":
                return None
            if line.startswith("X-GNOME-Autostart-enabled=") and line.split("=", 1)[1].strip().lower() == "false":
                return None
            if line.startswith("Exec="):
                exec_value = line.split("=", 1)[1].strip()
        return exec_value or None

    def write(self, value: str) -> bool:
        """Create or atomically replace the XDG autostart ``.desktop`` file."""
        path = self.entry_path
        content = (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Version=1.0\n"
            f"Name={APP_CONFIG.APP_NAME}\n"
            "Comment=Persian (Jalali/Shamsi) system tray calendar\n"
            f"Exec={value}\n"
            "Icon=shamsitray\n"
            "Terminal=false\n"
            "Categories=Utility;Calendar;\n"
            "X-GNOME-Autostart-enabled=true\n"
        )
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text(content, encoding="utf-8")
            os.replace(tmp, path)
            return True
        except OSError as e:
            logger.error(f"Error writing XDG autostart entry {path}: {e}")
            return False

    def delete(self) -> bool:
        """Remove the XDG autostart ``.desktop`` file; True when absent."""
        path = self.entry_path
        try:
            path.unlink()
            return True
        except FileNotFoundError:
            return True
        except OSError as e:
            logger.error(f"Error deleting XDG autostart entry {path}: {e}")
            return False

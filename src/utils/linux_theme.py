"""
Linux Theme Backend
-------------------
System light/dark theme detection and panel-ground heuristics across Linux
desktop environments (GNOME, KDE Plasma, XFCE, Cinnamon, MATE, LXQt, Hyprland,
Sway, COSMIC, etc.).

Resolution order for ``theme()``:
1. Qt 6 ``QGuiApplication.styleHints().colorScheme()`` (reads XDG Desktop Portal
   ``org.freedesktop.appearance.color-scheme`` on Wayland & X11).
2. GNOME ``gsettings`` (``org.gnome.desktop.interface color-scheme`` / ``gtk-theme``).
3. KDE Plasma ``~/.config/kdeglobals`` (``ColorScheme``).
4. ``GTK_THEME`` environment variable.
5. Fallback to ``APP_CONFIG.Theme.DARK`` when nothing reliable can be read.

For the tray icon's panel contrast (``taskbar_uses_light()``):
- ``SHAMSITRAY_PANEL_THEME`` (``light`` or ``dark``) overrides detection for
  custom panels (Waybar, Polybar, tint2, etc.).
- Standard GNOME keeps a dark top bar even in light app mode, so GNOME defaults
  to dark panel ground unless overridden.
- Other DEs follow the detected system light/dark mode.
"""
from pathlib import Path
import os
import subprocess
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication

from config import APP_CONFIG
from utils.logger import setup_logging

logger = setup_logging(__name__)


def _qt_color_scheme() -> Optional[bool]:
    """Return True for light, False for dark, or None when Qt cannot tell."""
    app = QGuiApplication.instance()
    if app is None:
        return None
    try:
        hints = app.styleHints()
        if hints is None:
            return None
        scheme = hints.colorScheme()
    except Exception as e:
        logger.debug(f"Could not query Qt styleHints().colorScheme(): {e}")
        return None
    if scheme == Qt.ColorScheme.Light:
        return True
    if scheme == Qt.ColorScheme.Dark:
        return False
    return None


def _gsettings_get(schema: str, key: str) -> Optional[str]:
    """Read one gsettings value, or None if unavailable."""
    try:
        result = subprocess.run(
            ["gsettings", "get", schema, key],
            capture_output=True,
            text=True,
            timeout=1.0,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip().strip("'\"")


def _gnome_is_light() -> Optional[bool]:
    """Check GNOME color-scheme / gtk-theme via gsettings."""
    scheme = _gsettings_get("org.gnome.desktop.interface", "color-scheme")
    if scheme:
        lowered = scheme.lower()
        if "dark" in lowered:
            return False
        if "light" in lowered:
            return True
    gtk_theme = _gsettings_get("org.gnome.desktop.interface", "gtk-theme")
    if gtk_theme:
        if "dark" in gtk_theme.lower():
            return False
        return True
    return None


def _kde_is_light() -> Optional[bool]:
    """Check KDE Plasma ~/.config/kdeglobals for ColorScheme."""
    xdg_config = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    kdeglobals = Path(xdg_config) / "kdeglobals"
    if not kdeglobals.is_file():
        return None
    try:
        text = kdeglobals.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("ColorScheme="):
            value = stripped.split("=", 1)[1].strip().lower()
            if not value:
                return None
            return "dark" not in value
    return None


def _env_gtk_theme_is_light() -> Optional[bool]:
    """Check GTK_THEME env var if explicitly set."""
    gtk_theme = os.environ.get("GTK_THEME", "").strip()
    if not gtk_theme:
        return None
    return "dark" not in gtk_theme.lower()


def _is_gnome_desktop() -> bool:
    desktops = os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
    return "GNOME" in desktops or "UNITY" in desktops


class LinuxThemeBackend:
    """Detects Linux desktop light/dark mode and panel contrast ground."""

    def _detect_system_light(self) -> Optional[bool]:
        """Return True for light, False for dark, or None when unknown."""
        for probe in (
            _qt_color_scheme,
            _gnome_is_light,
            _kde_is_light,
            _env_gtk_theme_is_light,
        ):
            verdict = probe()
            if verdict is not None:
                return verdict
        return None

    def theme(self) -> str:
        """Resolved theme key: ``APP_CONFIG.SYSTEM_LIGHT_THEME`` when the
        desktop is light, ``APP_CONFIG.Theme.DARK`` when dark or unknown."""
        try:
            light = self._detect_system_light()
        except Exception as e:
            logger.warning(f"Could not detect Linux desktop theme, defaulting to dark: {e}")
            return APP_CONFIG.Theme.DARK
        return (APP_CONFIG.SYSTEM_LIGHT_THEME if light is True
                else APP_CONFIG.Theme.DARK)

    def taskbar_uses_light(self) -> bool:
        """Whether the system tray panel background is light.

        Honors ``SHAMSITRAY_PANEL_THEME`` (``light``/``dark``) for custom bars
        like Waybar or Polybar. Standard GNOME keeps a dark top bar regardless
        of app theme, so GNOME defaults to dark panel ground unless overridden.
        """
        override = os.environ.get("SHAMSITRAY_PANEL_THEME", "").strip().lower()
        if override == "light":
            return True
        if override == "dark":
            return False
        if _is_gnome_desktop():
            return False
        try:
            return self._detect_system_light() is True
        except Exception as e:
            logger.warning(f"Could not detect panel mode, assuming dark: {e}")
            return False

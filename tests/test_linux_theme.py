"""Unit tests for the Linux desktop theme & panel contrast backend."""
from PySide6.QtCore import Qt

from config import APP_CONFIG
from utils import linux_theme
from utils.linux_theme import LinuxThemeBackend


def test_qt_color_scheme_light_and_dark(monkeypatch):
    backend = LinuxThemeBackend()
    monkeypatch.setattr(linux_theme, "_qt_color_scheme", lambda: True)
    assert backend.theme() == APP_CONFIG.SYSTEM_LIGHT_THEME

    monkeypatch.setattr(linux_theme, "_qt_color_scheme", lambda: False)
    assert backend.theme() == APP_CONFIG.Theme.DARK


def test_fallback_chain_defaults_dark_when_all_probes_unknown(monkeypatch):
    backend = LinuxThemeBackend()
    monkeypatch.setattr(linux_theme, "_qt_color_scheme", lambda: None)
    monkeypatch.setattr(linux_theme, "_gnome_is_light", lambda: None)
    monkeypatch.setattr(linux_theme, "_kde_is_light", lambda: None)
    monkeypatch.setattr(linux_theme, "_env_gtk_theme_is_light", lambda: None)
    assert backend.theme() == APP_CONFIG.Theme.DARK


def test_kdeglobals_detection(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    kdeglobals = tmp_path / "kdeglobals"
    kdeglobals.write_text("[General]\nColorScheme=BreezeDark\n", encoding="utf-8")
    assert linux_theme._kde_is_light() is False

    kdeglobals.write_text("[General]\nColorScheme=BreezeLight\n", encoding="utf-8")
    assert linux_theme._kde_is_light() is True


def test_gtk_theme_env_detection(monkeypatch):
    monkeypatch.setenv("GTK_THEME", "Adwaita:dark")
    assert linux_theme._env_gtk_theme_is_light() is False

    monkeypatch.setenv("GTK_THEME", "Adwaita")
    assert linux_theme._env_gtk_theme_is_light() is True

    monkeypatch.delenv("GTK_THEME", raising=False)
    assert linux_theme._env_gtk_theme_is_light() is None


def test_panel_contrast_override_and_gnome_dark_top_bar(monkeypatch):
    backend = LinuxThemeBackend()
    monkeypatch.setattr(linux_theme, "_qt_color_scheme", lambda: True)
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "GNOME")
    monkeypatch.delenv("SHAMSITRAY_PANEL_THEME", raising=False)
    # Standard GNOME keeps a dark top bar even in light app mode.
    assert backend.taskbar_uses_light() is False

    # Explicit user override wins on any DE (e.g., custom light shell/Waybar).
    monkeypatch.setenv("SHAMSITRAY_PANEL_THEME", "light")
    assert backend.taskbar_uses_light() is True

    monkeypatch.setenv("SHAMSITRAY_PANEL_THEME", "dark")
    assert backend.taskbar_uses_light() is False

    # On KDE Plasma, panel follows system light/dark mode.
    monkeypatch.delenv("SHAMSITRAY_PANEL_THEME", raising=False)
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")
    assert backend.taskbar_uses_light() is True


def test_qt_color_scheme_reads_live_style_hints(qapp, monkeypatch):
    class FakeHints:
        def __init__(self, scheme):
            self._scheme = scheme

        def colorScheme(self):
            return self._scheme

    monkeypatch.setattr(qapp, "styleHints", lambda: FakeHints(Qt.ColorScheme.Light))
    assert linux_theme._qt_color_scheme() is True
    monkeypatch.setattr(qapp, "styleHints", lambda: FakeHints(Qt.ColorScheme.Dark))
    assert linux_theme._qt_color_scheme() is False
    monkeypatch.setattr(qapp, "styleHints", lambda: FakeHints(Qt.ColorScheme.Unknown))
    assert linux_theme._qt_color_scheme() is None

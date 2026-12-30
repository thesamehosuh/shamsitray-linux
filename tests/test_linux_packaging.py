"""Tests for Linux packaging metadata, version consistency, and standalone window mode."""
from pathlib import Path
import subprocess
import sys

from core.app_controller import SystemTrayIcon
from utils.json_settings import JsonSettings
from config import APP_CONFIG


ROOT = Path(__file__).resolve().parent.parent


def test_version_consistency_script_passes():
    result = subprocess.run(
        [sys.executable, str(ROOT / "build" / "check_versions.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr + result.stdout


def test_desktop_entry_has_required_freedesktop_keys():
    desktop = (ROOT / "packaging" / "shamsitray.desktop").read_text(encoding="utf-8")
    assert "[Desktop Entry]" in desktop
    assert "Type=Application" in desktop
    assert "Exec=shamsitray" in desktop
    assert "Icon=shamsitray" in desktop
    assert "StartupWMClass=shamsitray" in desktop


def test_standalone_window_mode_exposes_menu_and_does_not_auto_dismiss(
    qtbot, user_data, fake_startup_registry
):
    controller = SystemTrayIcon(
        settings=JsonSettings(APP_CONFIG.SETTINGS_FILE_PATH),
        startup_registry=fake_startup_registry,
        standalone_mode=True,
    )
    try:
        cal = controller.calendar_widget
        assert cal._standalone_mode is True
        assert cal._dismisses_when_unpinned() is False
        controller.show_calendar()
        assert cal.isVisible() is True
        assert cal.menu_btn.isVisible() is True
        assert cal.standalone_close_btn.isVisible() is True
    finally:
        controller.event_watcher.stop()

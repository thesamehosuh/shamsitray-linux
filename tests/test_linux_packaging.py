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


def test_install_and_uninstall_scripts_valid_bash():
    for name in ("install.sh", "uninstall.sh", "bootstrap.sh"):
        script = ROOT / "packaging" / name
        res = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True, check=False)
        assert res.returncode == 0, f"{name} syntax error: {res.stderr}"

    help_res = subprocess.run(
        ["bash", str(ROOT / "packaging" / "install.sh"), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert help_res.returncode == 0
    assert "--no-launch" in help_res.stdout
    assert "--no-tray-setup" in help_res.stdout
    assert "--from-update" in help_res.stdout


def test_prepare_release_computes_conventional_bumps_and_notes():
    import importlib.util
    spec = importlib.util.spec_from_file_location("prepare_release", ROOT / "build" / "prepare_release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    assert mod.compute_next_version("1.5.0", [("fix(kde): panel inset", "")]) == "1.5.1"
    assert mod.compute_next_version("1.5.0", [("feat(gnome): native indicator", "")]) == "1.6.0"
    assert mod.compute_next_version("1.5.0", [("feat!: drop legacy", "")]) == "2.0.0"

    notes = mod.format_release_notes(
        "1.6.0",
        [("feat(gnome): native indicator", ""), ("fix(kde): panel inset", "")],
    )
    assert "### Features" in notes
    assert "### Bug Fixes" in notes
    assert "feat(gnome): native indicator" in notes


def test_make_installer_builds_verified_tarball_and_self_extracting_script(tmp_path):
    import importlib.util
    import json
    spec = importlib.util.spec_from_file_location("make_installer", ROOT / "build" / "make_installer.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    artifacts = mod.build_artifacts("1.5.0", tmp_path, notes="### Bug Fixes\n\n- fix(tray): test\n")
    assert artifacts["tarball"].is_file()
    assert artifacts["installer"].is_file()
    assert artifacts["pkgbuild"].is_file()
    assert artifacts["checksums"].is_file()
    feed = json.loads(artifacts["update_json"].read_text(encoding="utf-8"))
    assert feed["schema"] == 1
    assert feed["tag"] == "v1.5.0"
    assert feed["assets"][0]["name"] == "ShamsiTrayLinux-1.5.0.tar.gz"
    assert feed["assets"][0]["size"] == artifacts["tarball"].stat().st_size

    # Verify SHA256SUMS.txt matches both files cleanly
    res = subprocess.run(
        ["sha256sum", "-c", str(artifacts["checksums"])],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr + res.stdout


def test_gnome_extension_bundle_has_valid_metadata_and_schema():
    import json
    ext_dir = ROOT / "packaging" / "gnome-extension" / "shamsitray@thesamehosuh"
    meta = json.loads((ext_dir / "metadata.json").read_text(encoding="utf-8"))
    assert meta["uuid"] == "shamsitray@thesamehosuh"
    assert "51" in meta["shell-version"]
    assert (ext_dir / "extension.js").is_file()
    schema = (ext_dir / "schemas" / "org.gnome.shell.extensions.shamsitray.gschema.xml").read_text(encoding="utf-8")
    assert "panel-position" in schema


def test_menus_and_combo_popups_use_translucent_surfaces(qtbot):
    from PySide6.QtCore import Qt
    from ui.widgets.menu_widgets import CenteredTextMenu, PlainMenu, TrayMenu
    from utils.ui_helpers import DigitsFirstCombo, FittingCombo, WorkAreaCombo

    for menu_cls in (TrayMenu, CenteredTextMenu, PlainMenu):
        menu = menu_cls()
        qtbot.addWidget(menu)
        assert menu.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        assert bool(menu.windowFlags() & Qt.WindowType.NoDropShadowWindowHint)

    from PySide6.QtWidgets import QStyledItemDelegate
    for combo_cls in (WorkAreaCombo, DigitsFirstCombo, FittingCombo):
        combo = combo_cls()
        qtbot.addWidget(combo)
        assert isinstance(combo.itemDelegate(), QStyledItemDelegate)
        container = combo.view().parentWidget()
        assert container is not None
        assert container.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        assert bool(container.windowFlags() & Qt.WindowType.NoDropShadowWindowHint)


def test_sni_pixmap_converts_to_big_endian_argb32(qtbot):
    from PySide6.QtGui import QColor, QPixmap
    from utils.sni_tray import pixmap_to_sni_argb32, split_tooltip

    pm = QPixmap(2, 2)
    pm.fill(QColor(0x11, 0x22, 0x33, 0xFF))
    frames = pixmap_to_sni_argb32(pm)
    assert len(frames) == 1
    w, h, data = frames[0]
    assert (w, h) == (2, 2)
    assert data[:4] == bytes([0xFF, 0x11, 0x22, 0x33])
    assert split_tooltip("چهارشنبه\n1405/10/09\n09 دی") == ("چهارشنبه", "1405/10/09\n09 دی")


def test_kde_plasma_panel_insets_detects_vertical_right_floating_panel(tmp_path):
    from utils.ui_helpers import _kde_plasma_panel_insets

    (tmp_path / "plasma-org.kde.plasma.desktop-appletsrc").write_text(
        "[Containments][50]\nlastScreen=0\nlocation=6\n",
        encoding="utf-8",
    )
    (tmp_path / "plasmashellrc").write_text(
        "[PlasmaViews][Panel 50]\nfloating=1\n\n[PlasmaViews][Panel 50][Defaults]\nthickness=46\n",
        encoding="utf-8",
    )
    assert _kde_plasma_panel_insets(screen_index=0, config_dir=tmp_path) == (0, 0, 54, 0)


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
        assert "#000000" not in cal.menu_btn.styleSheet().lower()
    finally:
        controller.event_watcher.stop()

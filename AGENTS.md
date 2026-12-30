# AGENTS.md - ShamsiTray Linux Development Guide

ShamsiTray Linux is a dedicated Linux port (Wayland & X11) of
[ShamsiTray](https://github.com/ShamsiTray/ShamsiTray), a lightweight Persian
(Jalali/Shamsi) calendar app for the system tray with a standalone window
fallback for desktop environments without a tray (such as vanilla GNOME).

## 1. Project Overview

- **Stack**: Python 3.12+, PySide6 (Qt 6), `jdatetime`. Linux only.
- **Flavors**:
  - **Installed**: user data in `$XDG_DATA_HOME/shamsitray`
    (`~/.local/share/shamsitray`).
  - **Portable**: user data in `Data/` beside the binary when `portable.flag`
    is present.
- **Linux integrations**:
  - `src/utils/linux_theme.py` — XDG Desktop Portal / Qt `styleHints().colorScheme()`,
    GNOME `gsettings`, KDE `kdeglobals`, `GTK_THEME`, plus `SHAMSITRAY_PANEL_THEME`.
  - `src/utils/autostart.py` — XDG Autostart (`$XDG_CONFIG_HOME/autostart/shamsitray.desktop`).
  - `src/utils/system_events.py` — live `colorSchemeChanged`, universal
    wall-vs-monotonic clock-drift detector, and optional `systemd-logind` D-Bus
    `PrepareForSleep` listener.
  - `src/utils/notification_sound.py` — non-blocking `canberra-gtk-play` /
    `pw-play` / `paplay` / `aplay` with `SHAMSITRAY_REMINDER_SOUND` override.
  - `src/main.py` — `QGuiApplication.setDesktopFileName("shamsitray")`,
    single-instance `QLocalServer` wakeup, CLI flags (`--show`, `--window`,
    `--self-check`, `--version`), and automatic standalone window mode when
    no system tray is available.
  - `packaging/` — `shamsitray.desktop`, `install.sh`, `uninstall.sh`, and
    Arch `PKGBUILD`.

## 2. Quick Start

```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/python run.py
QT_QPA_PLATFORM=offscreen PYTEST_QT_API=pyside6 .venv/bin/python -m pytest
```

## 3. Verification Gates

```bash
python3 build/check_versions.py
ruff check src/ tests/ run.py build/
QT_QPA_PLATFORM=offscreen python3 run.py --self-check
QT_QPA_PLATFORM=offscreen PYTEST_QT_API=pyside6 python3 -m pytest
```

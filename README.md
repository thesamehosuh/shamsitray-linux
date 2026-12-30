<div dir="ltr" align="center">

[**فارسی**](README.fa.md) · [**Windows Version (Upstream)**](https://github.com/ShamsiTray/ShamsiTray)
</div>

<div align="center">
    <img src="assets/images/icons/logo.png" width="128px" height="128px"/>
</div>

<h1 align="center">
	ShamsiTray Linux
</h1>

<div align="center">
A lightweight Persian (Jalali/Shamsi) calendar app for Linux (Wayland & X11) that lives in your system tray — and gracefully falls back to a standalone desktop window on environments without a tray (such as vanilla GNOME).

<br>

[![Linux](https://img.shields.io/badge/Linux-Wayland%20%26%20X11-FCC624?style=flat&logo=linux&logoColor=black)](#)
[![MIT License](https://img.shields.io/badge/License-MIT-3979B8?style=flat)](#)
[![Windows Version](https://img.shields.io/badge/Windows%20Version-ShamsiTray%2FShamsiTray-0078D6?style=flat&logo=windows11&logoColor=white)](https://github.com/ShamsiTray/ShamsiTray)

</div>

> Looking for Windows? Use the original upstream project: [**ShamsiTray/ShamsiTray**](https://github.com/ShamsiTray/ShamsiTray).
> This repository is a dedicated Linux port forked from upstream.

## 🖼️ Screenshots
<div align="center">
  <p>
    <img src="assets/images/screenshots/tray-open.png" width="207" alt="Calendar popup" title="Calendar popup" />
    <img src="assets/images/screenshots/date-converter.png" width="271" alt="Date converter" title="Date converter" />
    <img src="assets/images/screenshots/event-manager.png" width="319" alt="Event manager" title="Event manager" />
  </p>
</div>

**More [Screenshots 📸](SCREENSHOTS.md)**

## ✨ Features

- **System Tray + Standalone Window Mode:** Shows today's Shamsi (Jalali) day in your panel tray (KDE Plasma, XFCE, Cinnamon, MATE, LXQt, Hyprland/Sway + Waybar, GNOME + AppIndicator) — and automatically opens as a clean standalone window with a built-in **Menu** button when no system tray is available (e.g. vanilla GNOME or minimal WMs).
- **Wayland & X11 Native:** Uses native Wayland interactive window dragging (`startSystemMove`), smart top/bottom panel popup placement, XDG Desktop Portal theme detection, and `shamsitray.desktop` app identity.
- **Date Converter & Date Distance:** Convert between Shamsi (Jalali) and Gregorian dates, or compute the exact distance between any two dates.
- **Events & Reminders:** Add one-time, monthly, or yearly recurring events with reminders up to 30 days in advance and desktop reminder chimes (PipeWire / PulseAudio / libcanberra / ALSA).
- **Event Manager:** Search, filter, edit, import, and export your events.
- **Holiday Viewer:** Browse official Iranian holidays year by year, with automatic holiday data updates.
- **70+ Themes:** Dark and light themes with live preview, favorites, and automatic follow-desktop-theme mode via XDG Desktop Portal / `gsettings` / `kdeglobals`.
- **XDG Native:** Stores user data in `$XDG_DATA_HOME/shamsitray` (`~/.local/share/shamsitray`), registers login autostart via `$XDG_CONFIG_HOME/autostart/shamsitray.desktop`, and reacts to suspend/resume & clock jumps via `systemd-logind` D-Bus + clock-drift detection (works on non-systemd distros too).

## 📦 Installation

### One-Line Install (Any Linux Distro)

```bash
curl -fsSL https://raw.githubusercontent.com/thesamehosuh/shamsitray-linux/main/packaging/bootstrap.sh | bash
```

Or download the single-file installer `ShamsiTrayLinux-<version>-installer.sh` from the [Releases](https://github.com/thesamehosuh/shamsitray-linux/releases) page and run:

```bash
bash ShamsiTrayLinux-*-installer.sh
```

### Install from Source

Requires Python 3.12+ (Qt 6 / PySide6 and `jdatetime` are reused from your distro when available, or installed automatically in an isolated venv).

```bash
git clone https://github.com/thesamehosuh/shamsitray-linux.git
cd shamsitray-linux
./packaging/install.sh
```

In-app updates (**بررسی بروزرسانی**) automatically download the verified release tarball, check its SHA-256 digest, and update your installation in place.

To uninstall (keeps your events & settings unless `--purge` is passed):

```bash
./packaging/uninstall.sh
```

### Distro Dependencies (Optional — Faster with System PySide6)

- **Arch Linux / Manjaro / EndeavourOS:**
  ```bash
  sudo pacman -S python pyside6 python-jdatetime
  ```
  Or build a native package with the included [`packaging/arch/PKGBUILD`](packaging/arch/PKGBUILD).
- **Fedora:**
  ```bash
  sudo dnf install python3 python3-pyside6 libcanberra-gtk3
  ```
- **Debian / Ubuntu / Mint / Pop!_OS:**
  ```bash
  sudo apt install python3-venv libegl1 libgl1 libxkbcommon0 libdbus-1-3 libcanberra-gtk3-module
  ```
- **openSUSE:**
  ```bash
  sudo zypper install python3-pyside6 libcanberra-gtk3-module
  ```

### Running from Source

```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run.py
```

## 🖥️ Desktop Environment Notes

- **KDE Plasma, XFCE, Cinnamon, MATE, LXQt, Hyprland/Sway (Waybar):** Uses a native `StatusNotifierItem` D-Bus host so single left-click toggles the calendar cleanly beside any panel edge (top, bottom, left, or right) and right-click opens ShamsiTray's centered Vazirmatn menu.
- **GNOME (45–51):**
  - `./packaging/install.sh` automatically installs and enables our native GNOME Shell top-bar extension (`shamsitray@thesamehosuh`) — no AppIndicator required, true single left-click calendar + right-click centered Vazirmatn menu. (On GNOME Wayland, log out and back in once after first install so GNOME Shell loads the new extension.)
  - Want the icon in the middle beside the clock? Run:
    ```bash
    gsettings --schemadir ~/.local/share/gnome-shell/extensions/shamsitray@thesamehosuh/schemas set org.gnome.shell.extensions.shamsitray panel-position 'center'
    ```
  - Without any tray host, ShamsiTray automatically opens in **Standalone Window Mode** (`shamsitray --window`) with a built-in **منو** button.
- **Custom Bars / Tiling WMs (Waybar, Polybar, tint2):**
  - Force tray glyph contrast for light or dark bars with `SHAMSITRAY_PANEL_THEME=light` or `SHAMSITRAY_PANEL_THEME=dark`.
  - Override or mute reminder chimes with `SHAMSITRAY_REMINDER_SOUND=/path/to/sound.wav` (or `SHAMSITRAY_REMINDER_SOUND=none`).
- **CLI Flags:**
  - `shamsitray` — start normally (or bring up the calendar if already running)
  - `shamsitray --show` — start in tray and immediately show the calendar popup
  - `shamsitray --window` — force standalone window mode
  - `shamsitray --self-check` — verify assets, fonts, and settings store headlessly
  - `shamsitray --version` — print version

## 💡 Usage Tips

- Single-click the tray icon (or re-run `shamsitray`) to open the calendar.
- Right-click the tray icon (or click **منو** in window mode) for Date Converter, Date Distance, Event Manager, Holiday Viewer, Themes, Autostart, Always-on-Top, Reminder Sound, Help, and Exit.
- Right-click any date cell to add/edit/remove events, copy the date, or see its distance from today.
- Right-click the month/year header (or press `Ctrl+G`) to jump to any date.
- Press `F1` anywhere for the built-in Persian manual.

## 📝 Credits

- Original Windows application: [**ShamsiTray/ShamsiTray**](https://github.com/ShamsiTray/ShamsiTray) (MIT License)
- Originally inspired by [LeoMoon JalaliTray](https://leomoon.com/downloads/desktop-apps/leomoon-jalalitray/) and [Widgetify](https://widgetify.ir/).

## 📜 License

Released under the [MIT License](LICENSE).

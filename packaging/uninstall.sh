#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/shamsitray-app"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/shamsitray"
BIN_FILE="$HOME/.local/bin/shamsitray"
DESKTOP_FILE="${XDG_DATA_HOME:-$HOME/.local/share}/applications/shamsitray.desktop"
ICON_FILE="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps/shamsitray.png"
AUTOSTART_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/autostart/shamsitray.desktop"
GNOME_EXT_UUID="shamsitray@thesamehosuh"
GNOME_EXT_DST="${XDG_DATA_HOME:-$HOME/.local/share}/gnome-shell/extensions/${GNOME_EXT_UUID}"

echo "==> Stopping any running ShamsiTray instance..."
if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    systemctl --user stop shamsitray.service shamsitray-manual.service >/dev/null 2>&1 || true
fi
if command -v pkill >/dev/null 2>&1; then
    pkill -f "${INSTALL_DIR}/run\.py" >/dev/null 2>&1 || true
fi

if [ -d "${GNOME_EXT_DST}" ]; then
    echo "==> Removing GNOME Shell extension (${GNOME_EXT_UUID})..."
    if command -v gnome-extensions >/dev/null 2>&1; then
        gnome-extensions disable "${GNOME_EXT_UUID}" >/dev/null 2>&1 || true
    fi
    rm -rf "${GNOME_EXT_DST}"
fi

echo "==> Removing ShamsiTray Linux..."
rm -rf "${INSTALL_DIR}"
rm -f "${BIN_FILE}" "${DESKTOP_FILE}" "${ICON_FILE}" "${AUTOSTART_FILE}"
rm -rf "${DATA_DIR}/tray_icons" "${DATA_DIR}/tray_state.json" "${DATA_DIR}"/tray_icon_*.png

if [ "${1:-}" = "--purge" ]; then
    echo "==> Removing user data (${DATA_DIR})..."
    rm -rf "${DATA_DIR}"
else
    echo "User events & settings were kept in: ${DATA_DIR}"
    echo "Pass --purge to delete user data as well."
fi

echo "ShamsiTray Linux uninstalled."

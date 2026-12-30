#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/shamsitray-app"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/shamsitray"
BIN_FILE="$HOME/.local/bin/shamsitray"
DESKTOP_FILE="${XDG_DATA_HOME:-$HOME/.local/share}/applications/shamsitray.desktop"
ICON_FILE="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps/shamsitray.png"
AUTOSTART_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/autostart/shamsitray.desktop"

echo "==> Removing ShamsiTray Linux..."
rm -rf "${INSTALL_DIR}"
rm -f "${BIN_FILE}" "${DESKTOP_FILE}" "${ICON_FILE}" "${AUTOSTART_FILE}"

if [ "${1:-}" = "--purge" ]; then
    echo "==> Removing user data (${DATA_DIR})..."
    rm -rf "${DATA_DIR}"
else
    echo "User events & settings were kept in: ${DATA_DIR}"
    echo "Pass --purge to delete user data as well."
fi

echo "ShamsiTray Linux uninstalled."

#!/usr/bin/env bash
set -euo pipefail

# ShamsiTray Linux installer (per-user, works across Arch, Debian/Ubuntu, Fedora, openSUSE, etc.)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/shamsitray-app"
BIN_DIR="$HOME/.local/bin"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps"

echo "==> Installing ShamsiTray Linux into ${INSTALL_DIR}"

if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 (3.12+) is required." >&2
    exit 1
fi

mkdir -p "${INSTALL_DIR}" "${BIN_DIR}" "${APP_DIR}" "${ICON_DIR}"

# Copy application source & assets cleanly
rm -rf "${INSTALL_DIR}/src" "${INSTALL_DIR}/assets"
cp -r "${REPO_ROOT}/src" "${INSTALL_DIR}/src"
cp -r "${REPO_ROOT}/assets" "${INSTALL_DIR}/assets"
cp "${REPO_ROOT}/run.py" "${INSTALL_DIR}/run.py"
cp "${REPO_ROOT}/requirements.txt" "${INSTALL_DIR}/requirements.txt"

# Reuse system PySide6 when available (e.g. Arch python-pyside6 / Fedora python3-pyside6)
# and fall back to pip inside the app venv for missing packages.
if [ ! -d "${INSTALL_DIR}/.venv" ]; then
    echo "==> Creating virtual environment..."
    python3 -m venv --system-site-packages "${INSTALL_DIR}/.venv"
fi

VENV_PY="${INSTALL_DIR}/.venv/bin/python"
MISSING_PKGS=()
"${VENV_PY}" -c "import PySide6" >/dev/null 2>&1 || MISSING_PKGS+=("pyside6-essentials>=6.7.0")
"${VENV_PY}" -c "import jdatetime" >/dev/null 2>&1 || MISSING_PKGS+=("jdatetime>=5.0.0")

if [ ${#MISSING_PKGS[@]} -gt 0 ]; then
    echo "==> Installing Python dependencies: ${MISSING_PKGS[*]}"
    "${VENV_PY}" -m pip install --upgrade pip >/dev/null 2>&1 || true
    "${VENV_PY}" -m pip install "${MISSING_PKGS[@]}"
fi

cat > "${BIN_DIR}/shamsitray" <<EOF
#!/usr/bin/env bash
exec "${VENV_PY}" "${INSTALL_DIR}/run.py" "\$@"
EOF
chmod +x "${BIN_DIR}/shamsitray"

cp "${REPO_ROOT}/assets/images/icons/logo.png" "${ICON_DIR}/shamsitray.png"
sed "s|^Exec=shamsitray|Exec=${BIN_DIR}/shamsitray|g" \
    "${REPO_ROOT}/packaging/shamsitray.desktop" > "${APP_DIR}/shamsitray.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "${APP_DIR}" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t "${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor" >/dev/null 2>&1 || true
fi

echo "==> Running self-check..."
QT_QPA_PLATFORM=offscreen "${BIN_DIR}/shamsitray" --self-check

echo ""
echo "ShamsiTray Linux installed successfully!"
echo "  Run: ${BIN_DIR}/shamsitray"
echo "  Window mode (for DEs without system tray): ${BIN_DIR}/shamsitray --window"
if [[ ":${PATH}:" != *":${BIN_DIR}:"* ]]; then
    echo "  Note: Add ${BIN_DIR} to your PATH to run 'shamsitray' directly."
fi

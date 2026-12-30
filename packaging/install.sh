#!/usr/bin/env bash
set -euo pipefail

# ShamsiTray Linux installer (per-user, works across Arch, Debian/Ubuntu, Fedora, openSUSE, etc.)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/shamsitray-app"
BIN_DIR="$HOME/.local/bin"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps"
GNOME_EXT_UUID="shamsitray@thesamehosuh"
GNOME_EXT_SRC="${REPO_ROOT}/packaging/gnome-extension/${GNOME_EXT_UUID}"
GNOME_EXT_DST="${XDG_DATA_HOME:-$HOME/.local/share}/gnome-shell/extensions/${GNOME_EXT_UUID}"

AUTO_LAUNCH=1
AUTO_TRAY_SETUP=1
FROM_UPDATE=0

for arg in "$@"; do
    case "$arg" in
        --no-launch)
            AUTO_LAUNCH=0
            ;;
        --no-tray-setup)
            AUTO_TRAY_SETUP=0
            ;;
        --from-update)
            FROM_UPDATE=1
            ;;
        -h|--help)
            cat <<'EOF'
Usage: ./packaging/install.sh [OPTIONS]

Options:
  --no-launch      Install without automatically starting ShamsiTray
  --no-tray-setup  Skip automatic GNOME top-bar extension setup
  --from-update    Internal flag used by the in-app updater
  -h, --help       Show this help message
EOF
            exit 0
            ;;
        *)
            echo "Unknown option: $arg (use --help for usage)" >&2
            exit 1
            ;;
    esac
done

dbus_name_has_owner() {
    local name="$1"
    if command -v gdbus >/dev/null 2>&1; then
        gdbus call --session \
            --dest org.freedesktop.DBus \
            --object-path /org/freedesktop/DBus \
            --method org.freedesktop.DBus.NameHasOwner \
            "$name" 2>/dev/null | grep -q "true"
        return $?
    fi
    return 1
}

wait_for_dbus_name() {
    local name="$1"
    local attempts="${2:-10}"
    local i
    for ((i = 0; i < attempts; i++)); do
        if dbus_name_has_owner "$name"; then
            return 0
        fi
        sleep 0.3
    done
    return 1
}

ensure_gnome_ext_enabled_in_gsettings() {
    local ext_uuid="$1"
    if ! command -v gsettings >/dev/null 2>&1; then
        return 0
    fi
    local cur_enabled
    cur_enabled="$(gsettings get org.gnome.shell enabled-extensions 2>/dev/null || true)"
    if [[ -n "$cur_enabled" && "$cur_enabled" != *"$ext_uuid"* ]]; then
        local updated_enabled
        updated_enabled="$("${VENV_PY}" - "$cur_enabled" "$ext_uuid" <<'PYEOF'
import ast
import sys

raw, uuid = sys.argv[1].strip(), sys.argv[2]
items = [] if raw.startswith("@as") else list(ast.literal_eval(raw))
if uuid not in items:
    items.append(uuid)
print(repr(items))
PYEOF
        )"
        if [ -n "$updated_enabled" ]; then
            gsettings set org.gnome.shell enabled-extensions "$updated_enabled" >/dev/null 2>&1 || true
        fi
    fi
}

setup_gnome_tray_support() {
    local desktop_lc
    desktop_lc="$(printf '%s' "${XDG_CURRENT_DESKTOP:-}" | tr '[:upper:]' '[:lower:]')"
    if [[ "$desktop_lc" != *gnome* ]]; then
        return 0
    fi
    if [ ! -d "${GNOME_EXT_SRC}" ]; then
        return 0
    fi

    echo "==> Installing native GNOME Shell indicator (${GNOME_EXT_UUID})..."
    mkdir -p "$(dirname "${GNOME_EXT_DST}")"
    rm -rf "${GNOME_EXT_DST}"
    cp -r "${GNOME_EXT_SRC}" "${GNOME_EXT_DST}"

    if [ -d "${GNOME_EXT_DST}/schemas" ] && command -v glib-compile-schemas >/dev/null 2>&1; then
        glib-compile-schemas "${GNOME_EXT_DST}/schemas"
    fi

    if command -v gnome-extensions >/dev/null 2>&1; then
        gnome-extensions enable "${GNOME_EXT_UUID}" >/dev/null 2>&1 || true
    fi
    ensure_gnome_ext_enabled_in_gsettings "${GNOME_EXT_UUID}"

    if [ "${FROM_UPDATE}" -eq 0 ] && { [ -n "${WAYLAND_DISPLAY:-}" ] || [ -n "${DISPLAY:-}" ]; }; then
        if wait_for_dbus_name "io.github.thesamehosuh.ShamsiTrayGnome" 10; then
            echo "    Native GNOME top-bar indicator is active!"
        else
            echo "    Installed & pre-enabled ${GNOME_EXT_UUID}."
            echo "    GNOME Wayland needs one log-out/log-in to load the new extension"
            echo "    (left-click = calendar below icon, right-click = centered Vazirmatn menu)."
        fi
    fi
}

stop_existing_instances() {
    if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
        systemctl --user stop shamsitray.service shamsitray-manual.service >/dev/null 2>&1 || true
    fi
    if command -v pkill >/dev/null 2>&1; then
        pkill -f "${INSTALL_DIR}/run\.py" >/dev/null 2>&1 || true
    fi
    sleep 0.4
}

launch_app() {
    if [ -z "${WAYLAND_DISPLAY:-}" ] && [ -z "${DISPLAY:-}" ]; then
        return 0
    fi

    echo "==> Launching ShamsiTray..."
    stop_existing_instances

    if command -v systemd-run >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
        systemd-run --user --unit=shamsitray --collect \
            --description="ShamsiTray Persian Calendar" \
            "${BIN_DIR}/shamsitray" >/dev/null 2>&1
    elif command -v setsid >/dev/null 2>&1; then
        setsid -f "${BIN_DIR}/shamsitray" >/dev/null 2>&1 </dev/null
    else
        nohup "${BIN_DIR}/shamsitray" >/dev/null 2>&1 </dev/null &
    fi
}

echo "==> Installing ShamsiTray Linux into ${INSTALL_DIR}"

if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 (3.12+) is required." >&2
    exit 1
fi

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'; then
    echo "Error: Python 3.12+ is required (found $(python3 --version 2>&1))." >&2
    exit 1
fi

mkdir -p "${INSTALL_DIR}" "${BIN_DIR}" "${APP_DIR}" "${ICON_DIR}"

# Copy application source & assets cleanly
rm -rf "${INSTALL_DIR}/src" "${INSTALL_DIR}/assets"
cp -r "${REPO_ROOT}/src" "${INSTALL_DIR}/src"
cp -r "${REPO_ROOT}/assets" "${INSTALL_DIR}/assets"
cp "${REPO_ROOT}/run.py" "${INSTALL_DIR}/run.py"
cp "${REPO_ROOT}/requirements.txt" "${INSTALL_DIR}/requirements.txt"

# Reuse system PySide6/PyGObject when available (e.g. Arch python-pyside6 /
# python-gobject, Fedora python3-pyside6, Ubuntu python3-gi) and fall back to
# pip inside the app venv for any missing packages.
if [ ! -d "${INSTALL_DIR}/.venv" ]; then
    echo "==> Creating virtual environment..."
    if ! python3 -m venv --system-site-packages "${INSTALL_DIR}/.venv"; then
        rm -rf "${INSTALL_DIR}/.venv"
        echo "" >&2
        echo "Error: Could not create Python virtual environment." >&2
        if command -v apt-get >/dev/null 2>&1; then
            echo "  On Ubuntu/Debian, install venv support first: sudo apt install python3-venv" >&2
        fi
        exit 1
    fi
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

if [ "${AUTO_TRAY_SETUP}" -eq 1 ]; then
    setup_gnome_tray_support
fi

if [ "${AUTO_LAUNCH}" -eq 1 ]; then
    launch_app
fi

echo ""
echo "ShamsiTray Linux installed successfully!"
if [ "${AUTO_LAUNCH}" -eq 1 ] && { [ -n "${WAYLAND_DISPLAY:-}" ] || [ -n "${DISPLAY:-}" ]; }; then
    if dbus_name_has_owner "io.github.thesamehosuh.ShamsiTrayGnome"; then
        echo "  Running with native GNOME top-bar indicator (left-click: calendar, right-click: menu)."
    elif dbus_name_has_owner "org.kde.StatusNotifierWatcher"; then
        echo "  Running in your system tray."
    else
        echo "  Running in standalone window mode."
    fi
else
    echo "  Run: ${BIN_DIR}/shamsitray"
fi
echo "  Standalone window: ${BIN_DIR}/shamsitray --window"
if [[ ":${PATH}:" != *":${BIN_DIR}:"* ]]; then
    echo "  Note: Add ${BIN_DIR} to your PATH to run 'shamsitray' directly."
fi

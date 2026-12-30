import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';

const DBUS_NAME = 'io.github.thesamehosuh.ShamsiTrayGnome';
const INDICATOR_ID = 'shamsitray-indicator';

function getDataDir() {
    const xdgData = GLib.getenv('XDG_DATA_HOME');
    if (xdgData && xdgData.length > 0)
        return GLib.build_filenamev([xdgData, 'shamsitray']);
    return GLib.build_filenamev([GLib.get_home_dir(), '.local', 'share', 'shamsitray']);
}

const ShamsiTrayIndicator = GObject.registerClass(
class ShamsiTrayIndicator extends PanelMenu.Button {
    _init(onActivate) {
        // dontCreateMenu = true so GNOME does not intercept clicks with an empty panel menu.
        super._init(0.5, 'ShamsiTray', true);
        this._clickGesture?.set_enabled(false);
        this._onActivate = onActivate;
        this._tooltipText = 'شمسی‌تری';
        this._tooltipLabel = null;
        this._tooltipTimeoutId = 0;

        this._box = new St.BoxLayout({style_class: 'panel-status-indicators-box'});
        this._icon = new St.Icon({
            style_class: 'system-status-icon',
            icon_size: 20,
        });
        this._fallbackLabel = new St.Label({
            text: '',
            y_align: Clutter.ActorAlign.CENTER,
            visible: false,
        });
        this._box.add_child(this._icon);
        this._box.add_child(this._fallbackLabel);
        this.add_child(this._box);

        this.connect('notify::hover', () => {
            if (this.hover)
                this._scheduleTooltip();
            else
                this._hideTooltip();
        });
        this.connect('destroy', () => this._hideTooltip());
    }

    setDayState(iconPath, dayText, tooltipText) {
        this._tooltipText = tooltipText || 'شمسی‌تری';
        if (iconPath && GLib.file_test(iconPath, GLib.FileTest.EXISTS)) {
            this._icon.gicon = new Gio.FileIcon({file: Gio.File.new_for_path(iconPath)});
            this._icon.visible = true;
            this._fallbackLabel.visible = false;
        } else if (dayText) {
            this._fallbackLabel.text = dayText;
            this._fallbackLabel.visible = true;
            this._icon.visible = false;
        }
    }

    _anchorRect() {
        const [x, y] = this.get_transformed_position();
        const [w, h] = this.get_transformed_size();
        return [Math.round(x), Math.round(y), Math.round(w), Math.round(h)];
    }

    vfunc_button_press_event(event) {
        this._hideTooltip();
        const button = event.get_button();
        const rect = this._anchorRect();
        if (button === Clutter.BUTTON_PRIMARY || button === Clutter.BUTTON_MIDDLE) {
            this._onActivate('TOGGLE_CALENDAR', rect);
            return Clutter.EVENT_STOP;
        }
        if (button === Clutter.BUTTON_SECONDARY) {
            this._onActivate('SHOW_MENU', rect);
            return Clutter.EVENT_STOP;
        }
        return Clutter.EVENT_PROPAGATE;
    }

    _scheduleTooltip() {
        this._cancelTooltipTimer();
        this._tooltipTimeoutId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 450, () => {
            this._tooltipTimeoutId = 0;
            if (this.hover)
                this._showTooltip();
            return GLib.SOURCE_REMOVE;
        });
    }

    _cancelTooltipTimer() {
        if (this._tooltipTimeoutId) {
            GLib.Source.remove(this._tooltipTimeoutId);
            this._tooltipTimeoutId = 0;
        }
    }

    _showTooltip() {
        this._hideTooltip();
        if (!this._tooltipText)
            return;

        const label = new St.Label({
            text: this._tooltipText,
            style: [
                'background-color: rgba(24, 24, 28, 0.94)',
                'color: #f4f4f6',
                'border: 1px solid rgba(255, 255, 255, 0.14)',
                'border-radius: 8px',
                'padding: 6px 10px',
                'font-family: "Vazirmatn", sans-serif',
                'font-size: 12px',
                'text-align: right',
            ].join('; '),
        });
        Main.layoutManager.addChrome(label);
        this._tooltipLabel = label;

        const [ax, ay, aw, ah] = this._anchorRect();
        const monitor = Main.layoutManager.findMonitorForActor(this);
        const [, natW] = label.get_preferred_width(-1);
        const [, natH] = label.get_preferred_height(natW);
        let x = Math.round(ax + aw / 2 - natW / 2);
        let y = Math.round(ay + ah + 6);
        if (monitor) {
            x = Math.max(monitor.x + 6, Math.min(x, monitor.x + monitor.width - natW - 6));
            y = Math.max(monitor.y + 6, Math.min(y, monitor.y + monitor.height - natH - 6));
        }
        label.set_position(x, y);
    }

    _hideTooltip() {
        this._cancelTooltipTimer();
        if (this._tooltipLabel) {
            Main.layoutManager.removeChrome(this._tooltipLabel);
            this._tooltipLabel.destroy();
            this._tooltipLabel = null;
        }
    }
});

export default class ShamsiTrayExtension extends Extension {
    enable() {
        this._settings = this.getSettings();
        this._dataDir = getDataDir();
        this._statePath = GLib.build_filenamev([this._dataDir, 'tray_state.json']);
        this._socketPath = null;
        this._dbusOwnerId = Gio.DBus.own_name(
            Gio.BusType.SESSION,
            DBUS_NAME,
            Gio.BusNameOwnerFlags.NONE,
            null,
            null,
            null,
        );

        this._indicator = null;
        this._mountIndicator();

        this._posChangedId = this._settings.connect('changed::panel-position', () => {
            this._mountIndicator();
        });

        this._startMonitor();
        this._reloadState();
    }

    disable() {
        if (this._posChangedId && this._settings) {
            this._settings.disconnect(this._posChangedId);
            this._posChangedId = 0;
        }
        if (this._monitor) {
            this._monitor.cancel();
            this._monitor = null;
        }
        if (this._reloadTimeoutId) {
            GLib.Source.remove(this._reloadTimeoutId);
            this._reloadTimeoutId = 0;
        }
        if (this._indicator) {
            this._indicator.destroy();
            this._indicator = null;
        }
        if (this._dbusOwnerId) {
            Gio.DBus.unown_name(this._dbusOwnerId);
            this._dbusOwnerId = 0;
        }
        this._settings = null;
        this._socketPath = null;
    }

    _mountIndicator() {
        if (this._indicator) {
            this._indicator.destroy();
            this._indicator = null;
        }
        const pos = this._settings?.get_string('panel-position') || 'right';
        const validPos = ['left', 'center', 'right'].includes(pos) ? pos : 'right';
        this._indicator = new ShamsiTrayIndicator((cmd, rect) => this._sendCommand(cmd, rect));
        Main.panel.addToStatusArea(INDICATOR_ID, this._indicator, 1, validPos);
        this._reloadState();
    }

    _startMonitor() {
        try {
            const dir = Gio.File.new_for_path(this._dataDir);
            if (!dir.query_exists(null))
                dir.make_directory_with_parents(null);
            this._monitor = dir.monitor_directory(Gio.FileMonitorFlags.NONE, null);
            this._monitor.connect('changed', (_mon, file) => {
                if (!file)
                    return;
                const name = file.get_basename();
                if (name === 'tray_state.json')
                    this._scheduleReload();
            });
        } catch (e) {
            logError(e, 'ShamsiTray: failed to watch state directory');
        }
    }

    _scheduleReload() {
        if (this._reloadTimeoutId)
            GLib.Source.remove(this._reloadTimeoutId);
        this._reloadTimeoutId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 40, () => {
            this._reloadTimeoutId = 0;
            this._reloadState();
            return GLib.SOURCE_REMOVE;
        });
    }

    _reloadState() {
        if (!this._indicator)
            return;
        try {
            if (!GLib.file_test(this._statePath, GLib.FileTest.EXISTS)) {
                this._indicator.visible = false;
                return;
            }
            const [ok, bytes] = GLib.file_get_contents(this._statePath);
            if (!ok)
                return;
            const state = JSON.parse(new TextDecoder('utf-8').decode(bytes));
            this._socketPath = state.socket || null;
            this._indicator.visible = Boolean(state.active);
            this._indicator.setDayState(state.icon || '', state.day_text || '', state.tooltip || '');
        } catch (e) {
            logError(e, 'ShamsiTray: failed to read tray_state.json');
        }
    }

    _sendCommand(cmd, rect) {
        if (!this._socketPath) {
            this._reloadState();
        }
        const payload = `${cmd} ${rect[0]} ${rect[1]} ${rect[2]} ${rect[3]}\n`;
        if (this._socketPath && GLib.file_test(this._socketPath, GLib.FileTest.EXISTS)) {
            try {
                const client = new Gio.SocketClient();
                const address = Gio.UnixSocketAddress.new(this._socketPath);
                const conn = client.connect(address, null);
                const out = conn.get_output_stream();
                out.write_all(new TextEncoder().encode(payload), null);
                out.flush(null);
                conn.close(null);
                return;
            } catch (e) {
                logError(e, 'ShamsiTray: IPC socket send failed');
            }
        }
        // Fallback: start shamsitray if the daemon isn't running yet.
        try {
            const bin = GLib.build_filenamev([GLib.get_home_dir(), '.local', 'bin', 'shamsitray']);
            const exe = GLib.file_test(bin, GLib.FileTest.IS_EXECUTABLE) ? bin : 'shamsitray';
            Gio.Subprocess.new([exe, '--show'], Gio.SubprocessFlags.NONE);
        } catch (e) {
            logError(e, 'ShamsiTray: failed to launch app');
        }
    }
}

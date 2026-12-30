"""
Linux System Event Watcher
--------------------------

Watches OS-level signals the calendar and reminder engine care about across
Linux desktop environments and distros:

- **Clock jumps & resume from sleep**:
  1. Universal wall-clock vs monotonic-clock drift detector (works on every
     Linux distro — systemd, OpenRC, runit, s6 — with zero external deps).
  2. Optional ``systemd-logind`` D-Bus ``PrepareForSleep(bool)`` listener via
     ``PySide6.QtDBus`` for instant wake notification when available.
- **System theme flips**:
  Hooks ``QGuiApplication.styleHints().colorSchemeChanged`` so the app follows
  XDG Desktop Portal light/dark toggles live on GNOME, KDE Plasma, Hyprland,
  Sway, COSMIC, XFCE, and other portal-aware desktops.
"""
import time
from typing import Callable, Optional

from PySide6.QtCore import QObject, QTimer, SLOT, Slot
from PySide6.QtGui import QGuiApplication
import shiboken6

from .logger import setup_logging

logger = setup_logging(__name__)

# Drift threshold between wall-clock elapsed time and monotonic elapsed time.
# Normal timer jitter is a few milliseconds; suspend/resume, NTP step changes,
# or manual clock adjustments exceed this easily.
CLOCK_DRIFT_POLL_MS = 5000
CLOCK_DRIFT_THRESHOLD_S = 3.0


class SystemEventWatcher(QObject):
    """Cross-distro Linux watcher for time jumps, suspend resume, and theme flips."""

    def __init__(
        self,
        on_time_change_callback: Callable[[], None],
        on_theme_change_callback: Optional[Callable[[], None]] = None,
        parent: Optional[QObject] = None,
        *,
        enable_dbus: bool = True,
        poll_interval_ms: int = CLOCK_DRIFT_POLL_MS,
    ):
        super().__init__(parent)
        self.on_time_change_callback = on_time_change_callback
        self.on_theme_change_callback = on_theme_change_callback
        self._last_wall = time.time()
        self._last_mono = time.monotonic()
        self._dbus_connected = False
        self._style_hints_connected = False

        self._drift_timer = QTimer(self)
        self._drift_timer.setInterval(poll_interval_ms)
        self._drift_timer.timeout.connect(self._check_clock_drift)
        self._drift_timer.start()

        self._connect_theme_signal()
        if enable_dbus:
            self._connect_logind_sleep_signal()
        logger.debug("SystemEventWatcher initialized.")

    def _connect_theme_signal(self) -> None:
        app = QGuiApplication.instance()
        if app is None:
            return
        try:
            hints = app.styleHints()
            if hints is not None and hasattr(hints, "colorSchemeChanged"):
                hints.colorSchemeChanged.connect(self._on_color_scheme_changed)
                self._style_hints_connected = True
        except Exception as e:
            logger.debug(f"Could not connect colorSchemeChanged: {e}")

    def _connect_logind_sleep_signal(self) -> None:
        try:
            from PySide6.QtDBus import QDBusConnection
        except ImportError:
            return
        try:
            bus = QDBusConnection.systemBus()
            if not bus.isConnected():
                return
            ok = bus.connect(
                "org.freedesktop.login1",
                "/org/freedesktop/login1",
                "org.freedesktop.login1.Manager",
                "PrepareForSleep",
                self,
                SLOT("on_prepare_for_sleep(bool)"),
            )
            self._dbus_connected = bool(ok)
            if ok:
                logger.debug("Subscribed to systemd-logind PrepareForSleep D-Bus signal.")
        except Exception as e:
            logger.debug(f"Could not subscribe to logind PrepareForSleep: {e}")

    def _check_clock_drift(self) -> None:
        now_wall = time.time()
        now_mono = time.monotonic()
        wall_delta = now_wall - self._last_wall
        mono_delta = now_mono - self._last_mono
        self._last_wall = now_wall
        self._last_mono = now_mono
        if abs(wall_delta - mono_delta) >= CLOCK_DRIFT_THRESHOLD_S:
            logger.debug(
                "System clock jump or suspend/resume detected (wall=%.2fs, mono=%.2fs).",
                wall_delta, mono_delta,
            )
            if callable(self.on_time_change_callback):
                self.on_time_change_callback()

    @Slot(bool)
    def on_prepare_for_sleep(self, going_to_sleep: bool) -> None:
        """Fired by systemd-logind before suspend (True) and right after resume (False)."""
        if not going_to_sleep:
            # Reset baseline so the periodic drift timer does not double-fire.
            self._last_wall = time.time()
            self._last_mono = time.monotonic()
            logger.debug("System resumed from sleep (logind PrepareForSleep=false).")
            if callable(self.on_time_change_callback):
                self.on_time_change_callback()

    def _on_color_scheme_changed(self, *_args) -> None:
        logger.debug("Desktop colorSchemeChanged received.")
        if callable(self.on_theme_change_callback):
            self.on_theme_change_callback()

    def stop(self) -> None:
        """Stop timers and disconnect OS signals cleanly."""
        if not shiboken6.isValid(self):
            self._style_hints_connected = False
            self._dbus_connected = False
            return
        try:
            if shiboken6.isValid(self._drift_timer):
                self._drift_timer.stop()
        except RuntimeError:
            pass
        if self._style_hints_connected:
            app = QGuiApplication.instance()
            if app is not None:
                try:
                    app.styleHints().colorSchemeChanged.disconnect(
                        self._on_color_scheme_changed)
                except (RuntimeError, TypeError, AttributeError):
                    pass
            self._style_hints_connected = False
        if self._dbus_connected:
            try:
                from PySide6.QtDBus import QDBusConnection
                bus = QDBusConnection.systemBus()
                if bus.isConnected():
                    bus.disconnect(
                        "org.freedesktop.login1",
                        "/org/freedesktop/login1",
                        "org.freedesktop.login1.Manager",
                        "PrepareForSleep",
                        self,
                        SLOT("on_prepare_for_sleep(bool)"),
                    )
            except Exception:
                pass
            self._dbus_connected = False

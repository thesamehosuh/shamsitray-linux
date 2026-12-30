"""
Native StatusNotifierItem (SNI) D-Bus Tray Host
-----------------------------------------------

On Linux desktops hosting ``org.kde.StatusNotifierWatcher`` (KDE Plasma, XFCE,
LXQt, Cinnamon, MATE, Waybar, etc.), Qt's built-in ``QDBusTrayIcon`` exports
``QSystemTrayIcon.contextMenu()`` over ``com.canonical.dbusmenu`` — making the
desktop shell render a generic system menu instead of ShamsiTray's centered
Vazirmatn ``TrayMenu`` — and ignores ``ContextMenu(x, y)`` when no D-Bus menu
is attached.

This module registers a spec-compliant ``org.kde.StatusNotifierItem`` directly
on the session bus (via GLib/Gio, which runs directly on Qt's GLib main loop
on Linux) with:
- ``IconPixmap`` (``a(iiay)`` network-byte-order ARGB32) so the rendered
  Vazirmatn Persian day number renders identically across KDE Plasma, XFCE,
  Waybar, LXQt, Cinnamon, and MATE without icon-theme cache issues.
- ``ToolTip`` (``(sa(iiay)ss)``) carrying the Persian date, holidays, and events.
- ``Menu = "/NO_DBUSMENU"`` and ``ItemIsMenu = False`` so left/middle-click
  trigger ``Activate`` (calendar popup) and right-click triggers
  ``ContextMenu`` (ShamsiTray's real centered Vazirmatn ``TrayMenu``).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage, QPixmap

from utils.logger import setup_logging

logger = setup_logging(__name__)

try:
    import gi
    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib
    _HAS_GIO = True
except Exception:  # pragma: no cover - optional system binding
    Gio = None
    GLib = None
    _HAS_GIO = False

SNI_WATCHER_SERVICE = "org.kde.StatusNotifierWatcher"
SNI_WATCHER_PATH = "/StatusNotifierWatcher"
SNI_WATCHER_INTERFACE = "org.kde.StatusNotifierWatcher"
SNI_OBJECT_PATH = "/StatusNotifierItem"
SNI_INTERFACE = "org.kde.StatusNotifierItem"

_SNI_INTROSPECTION_XML = """
<node>
  <interface name="org.kde.StatusNotifierItem">
    <property name="Category" type="s" access="read"/>
    <property name="Id" type="s" access="read"/>
    <property name="Title" type="s" access="read"/>
    <property name="Status" type="s" access="read"/>
    <property name="WindowId" type="i" access="read"/>
    <property name="IconName" type="s" access="read"/>
    <property name="IconThemePath" type="s" access="read"/>
    <property name="IconPixmap" type="a(iiay)" access="read"/>
    <property name="OverlayIconName" type="s" access="read"/>
    <property name="OverlayIconPixmap" type="a(iiay)" access="read"/>
    <property name="AttentionIconName" type="s" access="read"/>
    <property name="AttentionIconPixmap" type="a(iiay)" access="read"/>
    <property name="AttentionMovieName" type="s" access="read"/>
    <property name="ToolTip" type="(sa(iiay)ss)" access="read"/>
    <property name="ItemIsMenu" type="b" access="read"/>
    <property name="Menu" type="o" access="read"/>
    <method name="ContextMenu">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <method name="Activate">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <method name="SecondaryActivate">
      <arg name="x" type="i" direction="in"/>
      <arg name="y" type="i" direction="in"/>
    </method>
    <method name="Scroll">
      <arg name="delta" type="i" direction="in"/>
      <arg name="orientation" type="s" direction="in"/>
    </method>
    <signal name="NewTitle"/>
    <signal name="NewIcon"/>
    <signal name="NewAttentionIcon"/>
    <signal name="NewOverlayIcon"/>
    <signal name="NewToolTip"/>
    <signal name="NewStatus">
      <arg name="status" type="s"/>
    </signal>
  </interface>
</node>
"""


def pixmap_to_sni_argb32(pixmap: QPixmap) -> list[tuple[int, int, bytes]]:
    """Convert a QPixmap to StatusNotifierItem ``a(iiay)`` big-endian ARGB32."""
    if pixmap is None or pixmap.isNull():
        return []
    image = pixmap.toImage().convertToFormat(QImage.Format.Format_ARGB32)
    width = image.width()
    height = image.height()
    if width <= 0 or height <= 0:
        return []
    raw = bytes(image.constBits())[: image.sizeInBytes()]
    # On little-endian CPUs QImage::Format_ARGB32 stores bytes as B, G, R, A.
    # StatusNotifierItem requires network byte order (big-endian: A, R, G, B).
    argb = bytearray(len(raw))
    if sys.byteorder == "little":
        argb[0::4] = raw[3::4]
        argb[1::4] = raw[2::4]
        argb[2::4] = raw[1::4]
        argb[3::4] = raw[0::4]
    else:
        argb[:] = raw
    return [(width, height, bytes(argb))]


def split_tooltip(tooltip: str) -> tuple[str, str]:
    """Split multiline ShamsiTray tooltip into SNI (title, body) strings."""
    lines = [line for line in (tooltip or "").splitlines() if line.strip()]
    if not lines:
        return ("ShamsiTray", "")
    if len(lines) == 1:
        return (lines[0], "")
    return (lines[0], "\n".join(lines[1:]))


def is_sni_watcher_available() -> bool:
    """True when an ``org.kde.StatusNotifierWatcher`` host is live on session D-Bus."""
    if not _HAS_GIO or Gio is None or GLib is None:
        return False
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        res = bus.call_sync(
            "org.freedesktop.DBus",
            "/org/freedesktop/DBus",
            "org.freedesktop.DBus",
            "NameHasOwner",
            GLib.Variant("(s)", (SNI_WATCHER_SERVICE,)),
            GLib.VariantType("(b)"),
            Gio.DBusCallFlags.NONE,
            1000,
            None,
        )
        return bool(res.unpack()[0])
    except Exception:
        return False


class SniTrayHost(QObject):
    """Spec-exact StatusNotifierItem host with custom Qt right-click menu."""

    activated = Signal(int, int)
    context_menu_requested = Signal(int, int)

    def __init__(self, _icons_dir: Optional[Path] = None, parent: Optional[QObject] = None):
        super().__init__(parent)
        self._title = "ShamsiTray"
        self._tooltip_title = "ShamsiTray"
        self._tooltip_body = ""
        self._status = "Active"
        self._icon_pixmap: list[tuple[int, int, bytes]] = []
        self._bus = None
        self._reg_id = 0
        self._name_owner_id = 0
        self._watcher_sub_id = 0
        self._registered = False
        self._service_name = f"org.kde.StatusNotifierItem-{os.getpid()}-1"

    @property
    def is_registered(self) -> bool:
        return self._registered

    def start(self, initial_pixmap: Optional[QPixmap] = None, initial_tooltip: str = "") -> bool:
        """Register ``/StatusNotifierItem`` on session D-Bus and notify the watcher."""
        if not _HAS_GIO or Gio is None or GLib is None:
            return False
        if not is_sni_watcher_available():
            return False

        if initial_pixmap is not None and not initial_pixmap.isNull():
            self._icon_pixmap = pixmap_to_sni_argb32(initial_pixmap)
        if initial_tooltip:
            self._tooltip_title, self._tooltip_body = split_tooltip(initial_tooltip)

        try:
            self._bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            node_info = Gio.DBusNodeInfo.new_for_xml(_SNI_INTROSPECTION_XML)
            iface_info = node_info.lookup_interface(SNI_INTERFACE)
            self._reg_id = self._bus.register_object(
                SNI_OBJECT_PATH,
                iface_info,
                self._on_method_call,
                self._on_get_property,
                None,
            )
            self._name_owner_id = Gio.bus_own_name_on_connection(
                self._bus,
                self._service_name,
                Gio.BusNameOwnerFlags.NONE,
                None,
                None,
            )
            self._watcher_sub_id = self._bus.signal_subscribe(
                "org.freedesktop.DBus",
                "org.freedesktop.DBus",
                "NameOwnerChanged",
                "/org/freedesktop/DBus",
                SNI_WATCHER_SERVICE,
                Gio.DBusSignalFlags.NONE,
                self._on_watcher_owner_changed,
                None,
            )
            self._register_with_watcher()
            self._registered = True
            return True
        except Exception as e:
            logger.debug(f"Could not start native SNI tray host: {e}")
            self.stop()
            return False

    def _register_with_watcher(self) -> None:
        if self._bus is None:
            return
        self._bus.call_sync(
            SNI_WATCHER_SERVICE,
            SNI_WATCHER_PATH,
            SNI_WATCHER_INTERFACE,
            "RegisterStatusNotifierItem",
            GLib.Variant("(s)", (self._service_name,)),
            None,
            Gio.DBusCallFlags.NONE,
            2000,
            None,
        )

    def _on_watcher_owner_changed(
        self, _conn, _sender, _path, _iface, _signal, params, _user_data
    ) -> None:
        name, _old_owner, new_owner = params.unpack()
        if name == SNI_WATCHER_SERVICE and new_owner:
            try:
                self._register_with_watcher()
            except Exception as e:
                logger.debug(f"Re-registering SNI item after watcher restart failed: {e}")

    def _on_method_call(
        self, _conn, _sender, _path, _iface, method_name, params, invocation
    ) -> None:
        if method_name in ("Activate", "SecondaryActivate"):
            x, y = params.unpack()
            invocation.return_value(None)
            self.activated.emit(int(x), int(y))
        elif method_name == "ContextMenu":
            x, y = params.unpack()
            invocation.return_value(None)
            self.context_menu_requested.emit(int(x), int(y))
        elif method_name == "Scroll":
            invocation.return_value(None)
        else:
            invocation.return_value(None)

    def _on_get_property(self, _conn, _sender, _path, _iface, prop_name):
        if prop_name == "Category":
            return GLib.Variant("s", "ApplicationStatus")
        if prop_name == "Id":
            return GLib.Variant("s", "shamsitray")
        if prop_name == "Title":
            return GLib.Variant("s", self._title)
        if prop_name == "Status":
            return GLib.Variant("s", self._status)
        if prop_name == "WindowId":
            return GLib.Variant("i", 0)
        if prop_name == "IconName":
            return GLib.Variant("s", "")
        if prop_name == "IconThemePath":
            return GLib.Variant("s", "")
        if prop_name == "IconPixmap":
            return GLib.Variant("a(iiay)", self._icon_pixmap)
        if prop_name in ("OverlayIconName", "AttentionIconName", "AttentionMovieName"):
            return GLib.Variant("s", "")
        if prop_name in ("OverlayIconPixmap", "AttentionIconPixmap"):
            return GLib.Variant("a(iiay)", [])
        if prop_name == "ToolTip":
            return GLib.Variant(
                "(sa(iiay)ss)", ("", [], self._tooltip_title, self._tooltip_body)
            )
        if prop_name == "ItemIsMenu":
            return GLib.Variant("b", False)
        if prop_name == "Menu":
            return GLib.Variant("o", "/NO_DBUSMENU")
        return None

    def _emit_signal(self, signal_name: str, params=None) -> None:
        if self._bus is None or not self._registered:
            return
        try:
            self._bus.emit_signal(
                None,
                SNI_OBJECT_PATH,
                SNI_INTERFACE,
                signal_name,
                params,
            )
        except Exception as e:
            logger.debug(f"Could not emit SNI signal {signal_name}: {e}")

    def update_icon_and_tooltip(self, pixmap: QPixmap, tooltip: str) -> None:
        """Update the ARGB32 day pixmap and tooltip and notify the tray host."""
        if not self._registered:
            return
        if pixmap is not None and not pixmap.isNull():
            self._icon_pixmap = pixmap_to_sni_argb32(pixmap)
            self._emit_signal("NewIcon")

        title, body = split_tooltip(tooltip)
        if title != self._tooltip_title or body != self._tooltip_body:
            self._tooltip_title = title
            self._tooltip_body = body
            self._emit_signal("NewToolTip")

    def stop(self) -> None:
        """Unregister from D-Bus cleanly."""
        self._registered = False
        if self._bus is not None:
            if self._watcher_sub_id:
                try:
                    self._bus.signal_unsubscribe(self._watcher_sub_id)
                except Exception:
                    pass
                self._watcher_sub_id = 0
            if self._reg_id:
                try:
                    self._bus.unregister_object(self._reg_id)
                except Exception:
                    pass
                self._reg_id = 0
            if self._name_owner_id:
                try:
                    Gio.bus_unown_name(self._name_owner_id)
                except Exception:
                    pass
                self._name_owner_id = 0
            self._bus = None

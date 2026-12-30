"""
Window Chrome
-------------

Shared "window furniture" for the frameless windows: a caption row with
close/minimize buttons and the Windows style tweak that restores native
minimize/sysmenu behaviour on frameless top-level windows. Every tool window
(date converter, tutorial, event manager, holiday viewer) reuses it from here.
"""
import ctypes
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import QHBoxLayout, QLabel

from config import APP_CONFIG
from utils.logger import setup_logging
from utils.ui_helpers import FocusRingButton, window_title_button_stylesheets

logger = setup_logging(__name__)
CLOSE_WINDOW_ACCESSIBLE_NAME = "بستن پنجره"
MINIMIZE_WINDOW_ACCESSIBLE_NAME = "کوچک کردن پنجره"

_X11_LIB = None
_X11_TRIED = False


class _XClientMessageData(ctypes.Union):
    _fields_ = [("l", ctypes.c_long * 5)]


class _XClientMessageEvent(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_int),
        ("serial", ctypes.c_ulong),
        ("send_event", ctypes.c_int),
        ("display", ctypes.c_void_p),
        ("window", ctypes.c_ulong),
        ("message_type", ctypes.c_ulong),
        ("format", ctypes.c_int),
        ("data", _XClientMessageData),
    ]


def _load_x11():
    global _X11_LIB, _X11_TRIED
    if _X11_TRIED:
        return _X11_LIB
    _X11_TRIED = True
    try:
        lib = ctypes.CDLL("libX11.so.6")
        lib.XOpenDisplay.restype = ctypes.c_void_p
        lib.XOpenDisplay.argtypes = [ctypes.c_char_p]
        lib.XDefaultRootWindow.restype = ctypes.c_ulong
        lib.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        lib.XInternAtom.restype = ctypes.c_ulong
        lib.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        lib.XChangeProperty.argtypes = [
            ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong,
            ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int,
        ]
        lib.XSendEvent.argtypes = [
            ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_long, ctypes.c_void_p,
        ]
        lib.XFlush.argtypes = [ctypes.c_void_p]
        lib.XCloseDisplay.argtypes = [ctypes.c_void_p]
        _X11_LIB = lib
    except OSError:
        _X11_LIB = None
    return _X11_LIB


def apply_skip_taskbar(window) -> None:
    """Set _NET_WM_STATE_SKIP_TASKBAR and _NET_WM_STATE_SKIP_PAGER on X11/XWayland.

    Qt 6's xcb backend sets _NET_WM_WINDOW_TYPE_UTILITY for Qt.WindowType.Tool
    but leaves _NET_WM_STATE empty, causing KWin/Plasma and other Linux panels
    to display a taskbar entry for popup windows like the calendar.
    """
    if QGuiApplication.platformName() != "xcb":
        return
    x11 = _load_x11()
    if x11 is None:
        return
    try:
        wid = int(window.winId())
    except Exception:
        return
    dpy = x11.XOpenDisplay(None)
    if not dpy:
        return
    try:
        atom_state = x11.XInternAtom(dpy, b"_NET_WM_STATE", 0)
        atom_skip_tb = x11.XInternAtom(dpy, b"_NET_WM_STATE_SKIP_TASKBAR", 0)
        atom_skip_pg = x11.XInternAtom(dpy, b"_NET_WM_STATE_SKIP_PAGER", 0)
        atoms = (ctypes.c_ulong * 2)(atom_skip_tb, atom_skip_pg)
        # XA_ATOM = 4, PropModeAppend = 2
        x11.XChangeProperty(dpy, wid, atom_state, 4, 32, 2, atoms, 2)

        # Also notify an already-running EWMH window manager (e.g. KWin) via ClientMessage.
        root = x11.XDefaultRootWindow(dpy)
        ev = _XClientMessageEvent()
        ev.type = 33  # ClientMessage
        ev.window = wid
        ev.message_type = atom_state
        ev.format = 32
        ev.data.l[0] = 1  # _NET_WM_STATE_ADD
        ev.data.l[1] = atom_skip_tb
        ev.data.l[2] = atom_skip_pg
        ev.data.l[3] = 1  # normal application source
        ev.data.l[4] = 0
        # SubstructureRedirectMask | SubstructureNotifyMask = 0x180000
        x11.XSendEvent(dpy, root, 0, 0x180000, ctypes.byref(ev))
        x11.XFlush(dpy)
    except Exception as e:
        logger.debug(f"Could not set _NET_WM_STATE_SKIP_TASKBAR: {e}")
    finally:
        x11.XCloseDisplay(dpy)


class WindowTitleBar(QHBoxLayout):
    """Caption row with FontAwesome close/minimize buttons and an optional title.

    Buttons are added on the left edge (mirrored to the right edge under the
    windows' RTL layout direction), matching the existing converter window.
    """

    def __init__(self, on_close, on_minimize=None, title: str = ""):
        super().__init__()
        # One gap for every item pair in the row: 30px icons, and - on the
        # windows whose bars host controls at the far edge - those controls
        # ride the same rhythm instead of the platform's default.
        self.setSpacing(8)
        self.exit_button = FocusRingButton(APP_CONFIG.FAS.FA_XMARK)
        self.minimize_button = FocusRingButton(APP_CONFIG.FAS.FA_MINUS)
        self.exit_button.setAccessibleName(CLOSE_WINDOW_ACCESSIBLE_NAME)
        self.minimize_button.setAccessibleName(MINIMIZE_WINDOW_ACCESSIBLE_NAME)
        for button in (self.exit_button, self.minimize_button):
            button.setFont(QFont(APP_CONFIG.FONT_AWESOME_FAMILY, 10))
            button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.addWidget(self.exit_button, alignment=Qt.AlignmentFlag.AlignVCenter)
        self.addWidget(self.minimize_button, alignment=Qt.AlignmentFlag.AlignVCenter)
        if title:
            title_label = QLabel(title)
            title_label.setObjectName("WindowTitleLabel")
            title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.addWidget(title_label, 1)
            self._title_label = title_label
        else:
            self.addStretch(1)
            self._title_label = None
        self.exit_button.clicked.connect(on_close)
        if on_minimize is not None:
            self.minimize_button.clicked.connect(on_minimize)
        else:
            self.minimize_button.hide()

    def update_styles(self):
        palette = APP_CONFIG.get_current_palette()
        close_style, minimize_style = window_title_button_stylesheets(palette)
        self.exit_button.setFixedSize(30, 30)
        self.minimize_button.setFixedSize(30, 30)
        self.exit_button.setStyleSheet(close_style)
        self.minimize_button.setStyleSheet(minimize_style)
        if self._title_label is not None:
            self._title_label.setStyleSheet(
                f"color: {palette['TEXT_COLOR']}; font-family: '{APP_CONFIG.FONT_FAMILY}'; "
                f"font-size: 16px; font-weight: bold; background: transparent; border: none;")


def apply_windows_styles(window) -> None:
    """No-op compatibility hook: Linux window managers honor Qt window flags directly."""
    return None

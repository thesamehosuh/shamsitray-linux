"""
Tray Menu Builder
-----------------

The tray context menu's composition: one builder assembles the menu the
controller shows (row order, separators, the checkbox rows and the
«close, then open» deferral so a tray click can still open nested dialogs).
It sits beside the row widgets in menu_widgets.py, while the state those
rows drive keeps its controller-side owner (the ``_toggle_*`` callbacks).

Every QWidgetAction also sets standard QAction text and checkable state so
Linux D-Bus tray hosts (GNOME AppIndicator, KDE Plasma, Waybar, XFCE) render
proper localized labels and checkboxes via ``com.canonical.dbusmenu`` while
in-app Qt popups (standalone window mode) keep the custom row widgets.
"""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QWidgetAction

from ui.widgets.checkbox import IconCheckboxActionWidget
from ui.widgets.menu_widgets import MenuActionWidget, TrayMenu


def close_menu_then(tray, callback):
    """Close the popup menu, then run callback once it has fully dismissed."""
    menu = tray.contextMenu()
    if menu:
        menu.close()
    tray._menu_deferral_payload = callback
    timer = QTimer(tray)
    timer.setSingleShot(True)
    timer.timeout.connect(tray._run_menu_deferral)
    tray._menu_deferral = timer
    timer.start(50)


def add_menu_action(tray, menu, text, slot):
    action = QWidgetAction(menu)
    # Standard QAction text is required by Qt's D-Bus menu exporter
    # (StatusNotifierItem / GNOME AppIndicator / KDE / Waybar), which ignores
    # QWidgetAction.defaultWidget() and reads action.text() directly.
    action.setText(text)
    widget = MenuActionWidget(text, parent=menu)
    widget.activate_on_release = True
    widget.triggered.connect(slot)
    action.triggered.connect(slot)
    action.setDefaultWidget(widget)
    menu.addAction(action)


def _add_checkbox_action(menu, text, initial_checked, handler, state_source=None):
    checked = bool(initial_checked)
    action = QWidgetAction(menu)
    action.setText(text)
    action.setCheckable(True)
    action.setChecked(checked)
    widget = IconCheckboxActionWidget(
        text, checked, parent=menu, state_source=state_source
    )
    action.setProperty("keepMenuOpen", True)

    def _on_widget_toggled(new_state: bool):
        handler(new_state)
        final_state = bool(state_source()) if state_source is not None else widget.isChecked()
        if action.isChecked() != final_state:
            action.setChecked(final_state)

    def _on_action_triggered(_checked: bool = False):
        widget.toggle()
        if action.isChecked() != widget.isChecked():
            action.setChecked(widget.isChecked())

    widget.toggled.connect(_on_widget_toggled)
    action.triggered.connect(_on_action_triggered)
    action.setDefaultWidget(widget)
    menu.addAction(action)
    return action


def add_theme_gallery_action(tray, menu):
    """The gallery row: opens the theme browser."""
    add_menu_action(tray, menu, "تم‌ها",
                    lambda: close_menu_then(tray, tray._open_theme_gallery))


def add_help_action(tray, menu):
    """The manual's tray door: same page as F1, reachable without the keys."""
    add_menu_action(tray, menu, "راهنما",
                    lambda: close_menu_then(tray, tray._open_help))


def add_startup_action(tray, menu):
    # Re-reads the application setting after the handler runs, so a failed
    # XDG autostart write leaves the tick showing what is actually true.
    _add_checkbox_action(
        menu,
        "راه اندازی همراه با سیستم",
        tray.is_open_at_login,
        tray._toggle_open_at_boot,
        state_source=lambda: tray.is_open_at_login,
    )


def add_always_on_top_action(tray, menu):
    _add_checkbox_action(
        menu,
        "تقویم همیشه در بالا",
        tray.always_on_top,
        tray._toggle_always_on_top,
    )


def add_reminder_sound_action(tray, menu):
    """The tray toggle for the reminder card's ping."""
    _add_checkbox_action(
        menu,
        "صدای یادآوری",
        tray._reminder_sound_enabled(),
        tray._toggle_reminder_sound,
    )


def add_auto_check_action(tray, menu):
    """The tray toggle for the automatic update check."""
    _add_checkbox_action(
        menu,
        "بررسی خودکار بروزرسانی",
        tray._auto_check_enabled(),
        tray._toggle_auto_update_check,
    )


def build_tray_menu(tray):
    """Compose the tray context menu; row order and separators live here."""
    menu = TrayMenu()
    add_menu_action(tray, menu, "تبدیل تاریخ",
                    lambda: close_menu_then(tray, tray._open_date_converter))
    menu.add_divider()
    add_menu_action(tray, menu, "فاصله دو تاریخ",
                    lambda: close_menu_then(tray, tray._open_date_distance))
    menu.add_divider()
    add_menu_action(tray, menu, "مدیریت رویدادها",
                    lambda: close_menu_then(tray, tray._open_event_manager))
    menu.add_divider()
    add_menu_action(tray, menu, "مشاهده تعطیلات",
                    lambda: close_menu_then(tray, tray._open_holiday_viewer))
    menu.add_divider()
    add_theme_gallery_action(tray, menu)
    menu.add_divider()
    add_startup_action(tray, menu)
    menu.add_divider()
    add_always_on_top_action(tray, menu)
    menu.add_divider()
    add_reminder_sound_action(tray, menu)
    menu.add_divider()
    add_auto_check_action(tray, menu)
    menu.add_divider()
    add_menu_action(tray, menu, "بررسی بروزرسانی",
                    lambda: close_menu_then(tray, lambda: tray._check_for_updates(manual=True)))
    menu.add_divider()
    add_help_action(tray, menu)
    menu.add_divider()
    add_menu_action(tray, menu, "خروج", QApplication.quit)
    return menu

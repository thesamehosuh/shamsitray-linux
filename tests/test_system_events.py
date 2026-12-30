"""Unit tests for the Linux SystemEventWatcher (clock drift, sleep resume, theme)."""
from utils import system_events
from utils.system_events import SystemEventWatcher


def test_clock_drift_fires_time_change_callback(qapp, monkeypatch):
    wall = [1000.0]
    mono = [100.0]
    monkeypatch.setattr(system_events.time, "time", lambda: wall[0])
    monkeypatch.setattr(system_events.time, "monotonic", lambda: mono[0])

    fired = []
    watcher = SystemEventWatcher(lambda: fired.append("time"), enable_dbus=False)
    try:
        # Normal 5s tick: wall and monotonic advance together -> no drift.
        wall[0] += 5.0
        mono[0] += 5.0
        watcher._check_clock_drift()
        assert fired == []

        # Clock jumps forward by 60s (NTP step or resume from suspend) -> fires!
        wall[0] += 65.0
        mono[0] += 5.0
        watcher._check_clock_drift()
        assert fired == ["time"]
    finally:
        watcher.stop()


def test_prepare_for_sleep_fires_only_on_resume(qapp):
    fired = []
    watcher = SystemEventWatcher(lambda: fired.append("resume"), enable_dbus=False)
    try:
        watcher.on_prepare_for_sleep(True)
        assert fired == []
        watcher.on_prepare_for_sleep(False)
        assert fired == ["resume"]
    finally:
        watcher.stop()


def test_theme_signal_forwards_to_callback(qapp):
    seen = []
    watcher = SystemEventWatcher(
        lambda: None,
        on_theme_change_callback=lambda: seen.append("theme"),
        enable_dbus=False,
    )
    try:
        watcher._on_color_scheme_changed()
        assert seen == ["theme"]
    finally:
        watcher.stop()

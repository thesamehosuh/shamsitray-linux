"""
Linux Reminder Notification Sound
---------------------------------
Non-blocking reminder chime playback across Linux audio stacks (PipeWire,
PulseAudio, libcanberra, ALSA) and sound themes (Freedesktop, KDE Ocean/Oxygen,
GNOME, Ubuntu).

Resolution order:
1. ``SHAMSITRAY_REMINDER_SOUND`` env var:
   - ``none`` / ``silent`` / ``off`` -> muted (no sound played).
   - path to an existing audio file -> played via ``pw-play`` / ``paplay`` / ``aplay``.
2. ``canberra-gtk-play`` with freedesktop event ID ``message-new-instant`` (honors
   the user's active desktop sound theme and alert mute settings).
3. First available system sound file from standard Freedesktop/KDE/GNOME paths
   played via ``pw-play`` (PipeWire) -> ``paplay`` (PulseAudio) -> ``aplay`` (ALSA).
4. Silent graceful fallback if no audio tool or sound asset is available.

Playback always runs on a short-lived daemon thread so the UI never stalls.
"""
import os
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Callable, Optional, Tuple

from utils.logger import setup_logging

logger = setup_logging(__name__)

SOUND_ENV_VAR = "SHAMSITRAY_REMINDER_SOUND"
DEFAULT_EVENT_ID = "message-new-instant"

CANDIDATE_SOUND_FILES = (
    "/usr/share/sounds/freedesktop/stereo/message-new-instant.oga",
    "/usr/share/sounds/ocean/stereo/message-new-instant.oga",
    "/usr/share/sounds/freedesktop/stereo/complete.oga",
    "/usr/share/sounds/freedesktop/stereo/bell.oga",
    "/usr/share/sounds/oxygen/stereo/message-new-instant.ogg",
    "/usr/share/sounds/gnome/default/alerts/drip.ogg",
    "/usr/share/sounds/ubuntu/stereo/message-new-instant.ogg",
)

KDE_PREFERRED_SOUND_FILES = (
    "/usr/share/sounds/ocean/stereo/message-new-instant.oga",
    "/usr/share/sounds/oxygen/stereo/message-new-instant.ogg",
    *CANDIDATE_SOUND_FILES,
)

_WARNED_UNPLAYED = False
_WARN_LOCK = threading.Lock()


class LinuxSoundProbe:
    """Inspects environment overrides, available audio players, and sound files."""

    def env_override(self) -> Optional[str]:
        raw = os.environ.get(SOUND_ENV_VAR)
        if raw is None:
            return None
        return raw.strip()

    def which(self, binary: str) -> Optional[str]:
        return shutil.which(binary)

    def file_exists(self, path: str) -> bool:
        return Path(path).is_file()


class LinuxSoundPlayer:
    """Runs the resolved playback command without blocking the UI."""

    def run_command(self, argv: list[str]) -> bool:
        try:
            result = subprocess.run(
                argv,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10.0,
                check=False,
            )
            return result.returncode == 0
        except (OSError, subprocess.SubprocessError) as e:
            logger.debug(f"Reminder sound command failed ({argv[0]}): {e}")
            return False


default_probe = LinuxSoundProbe()
default_player = LinuxSoundPlayer()


def reminder_plan(
    probe: Optional[LinuxSoundProbe] = None,
    exists: Optional[Callable[[str], bool]] = None,
) -> Tuple[str, Optional[list[str]]]:
    """Decide how to play the reminder ping: ``(kind, argv_or_None)``.

    Kinds: ``"silent"``, ``"canberra"``, ``"file"``.
    """
    probe = probe or default_probe
    check_exists = exists or probe.file_exists

    override = probe.env_override()
    if override is not None:
        if override.lower() in ("", "none", "silent", "off", "0"):
            return ("silent", None)
        if check_exists(override):
            cmd = _file_player_command(override, probe)
            if cmd is not None:
                return ("file", cmd)
        return ("silent", None)

    # Direct PipeWire/PulseAudio playback on a real sound file is preferred
    # over canberra-gtk-play: on KDE Plasma and PipeWire desktops,
    # canberra-gtk-play frequently exits 0 silently when GTK event-sounds are
    # disabled or the PulseAudio event role is muted.
    desktop_lc = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    candidates = KDE_PREFERRED_SOUND_FILES if "kde" in desktop_lc else CANDIDATE_SOUND_FILES
    for candidate in candidates:
        if check_exists(candidate):
            cmd = _file_player_command(candidate, probe)
            if cmd is not None:
                return ("file", cmd)

    canberra = probe.which("canberra-gtk-play")
    if canberra:
        return ("canberra", [canberra, "-i", DEFAULT_EVENT_ID, "-d", "ShamsiTray"])

    return ("silent", None)


def _file_player_command(path: str, probe: LinuxSoundProbe) -> Optional[list[str]]:
    """Pick the best available CLI audio player for ``path``."""
    for binary in ("pw-play", "paplay"):
        resolved = probe.which(binary)
        if resolved:
            return [resolved, path]
    if path.lower().endswith(".wav"):
        aplay = probe.which("aplay")
        if aplay:
            return [aplay, "-q", path]
    return None


def _warn_once(message: str) -> None:
    global _WARNED_UNPLAYED
    with _WARN_LOCK:
        if _WARNED_UNPLAYED:
            return
        _WARNED_UNPLAYED = True
    logger.warning(message)


def reset_sound_state() -> None:
    """Clear session warning state (used by tests)."""
    global _WARNED_UNPLAYED
    with _WARN_LOCK:
        _WARNED_UNPLAYED = False


def prewarm_reminder_sound(probe: Optional[LinuxSoundProbe] = None) -> None:
    """No-op prewarm hook kept for controller compatibility (Linux players are fast)."""
    return None


def play_reminder_sound(
    probe: Optional[LinuxSoundProbe] = None,
    player: Optional[LinuxSoundPlayer] = None,
    exists: Optional[Callable[[str], bool]] = None,
) -> Optional[threading.Thread]:
    """Play one reminder chime asynchronously on a daemon worker thread."""
    probe = probe or default_probe
    player = player or default_player

    def run() -> None:
        try:
            kind, argv = reminder_plan(probe, exists=exists)
        except Exception as e:
            logger.debug(f"Reminder sound plan failed: {e}")
            return
        if kind == "silent" or not argv:
            return
        if not player.run_command(argv):
            _warn_once(f"Reminder sound playback failed ({kind}: {argv[0]}).")

    try:
        worker = threading.Thread(target=run, name="reminder-sound", daemon=True)
        worker.start()
        return worker
    except Exception as e:
        logger.debug(f"Reminder sound worker did not start: {e}")
        return None

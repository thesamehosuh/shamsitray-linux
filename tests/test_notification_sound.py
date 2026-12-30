"""Unit tests for Linux reminder sound resolution and async playback."""
from utils import notification_sound as ns


class FakeProbe(ns.LinuxSoundProbe):
    def __init__(self, *, env=None, binaries=None, files=None):
        self._env = env
        self._binaries = binaries or {}
        self._files = set(files or ())

    def env_override(self):
        return self._env

    def which(self, binary):
        return self._binaries.get(binary)

    def file_exists(self, path):
        return path in self._files


class FakePlayer(ns.LinuxSoundPlayer):
    def __init__(self, succeed=True):
        self.calls = []
        self.succeed = succeed

    def run_command(self, argv):
        self.calls.append(list(argv))
        return self.succeed


def test_plan_prefers_pw_play_with_sound_file_over_canberra():
    sound_path = ns.CANDIDATE_SOUND_FILES[0]
    probe = FakeProbe(
        binaries={
            "canberra-gtk-play": "/usr/bin/canberra-gtk-play",
            "pw-play": "/usr/bin/pw-play",
        },
        files={sound_path},
    )
    kind, argv = ns.reminder_plan(probe)
    assert kind == "file"
    assert argv == ["/usr/bin/pw-play", sound_path]


def test_plan_falls_back_to_canberra_when_no_sound_file_found():
    probe = FakeProbe(binaries={"canberra-gtk-play": "/usr/bin/canberra-gtk-play"})
    kind, argv = ns.reminder_plan(probe)
    assert kind == "canberra"
    assert argv == ["/usr/bin/canberra-gtk-play", "-i", ns.DEFAULT_EVENT_ID, "-d", "ShamsiTray"]


def test_plan_honors_env_mute_and_custom_file():
    muted_probe = FakeProbe(env="none", binaries={"canberra-gtk-play": "/usr/bin/canberra-gtk-play"})
    assert ns.reminder_plan(muted_probe) == ("silent", None)

    custom = "/tmp/my-chime.wav"
    custom_probe = FakeProbe(env=custom, binaries={"aplay": "/usr/bin/aplay"}, files={custom})
    kind, argv = ns.reminder_plan(custom_probe)
    assert kind == "file"
    assert argv == ["/usr/bin/aplay", "-q", custom]


def test_play_reminder_sound_dispatches_on_worker_thread():
    ns.reset_sound_state()
    probe = FakeProbe(binaries={"canberra-gtk-play": "/usr/bin/canberra-gtk-play"})
    player = FakePlayer(succeed=True)
    worker = ns.play_reminder_sound(probe=probe, player=player)
    assert worker is not None
    worker.join(timeout=2.0)
    assert len(player.calls) == 1
    assert player.calls[0][0] == "/usr/bin/canberra-gtk-play"

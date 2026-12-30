"""Tests for Linux in-app update archive extraction and detached installation."""
import io
import tarfile
from pathlib import Path

from core import app_controller as controller_module
from core import linux_updater


def _make_tarball(dest: Path, entries: dict[str, bytes]) -> Path:
    with tarfile.open(dest, "w:gz") as tf:
        for name, content in entries.items():
            info = tarfile.TarInfo(name=name)
            info.size = len(content)
            tf.addfile(info, io.BytesIO(content))
    return dest


def test_apply_linux_installer_extracts_tarball_and_launches_detached(tmp_path, user_data):
    archive = _make_tarball(
        tmp_path / "ShamsiTrayLinux-1.5.1.tar.gz",
        {
            "ShamsiTrayLinux-1.5.1/packaging/install.sh": b"#!/usr/bin/env bash\necho ok\n",
            "ShamsiTrayLinux-1.5.1/run.py": b"print('ok')\n",
        },
    )
    launched = []

    def fake_popen(cmd, **kwargs):
        launched.append((cmd, kwargs))

    ok, detail = linux_updater.apply_linux_installer(archive, popen=fake_popen)
    assert ok is True, detail
    assert detail == ""
    assert len(launched) == 1
    cmd, kwargs = launched[0]
    assert cmd[0] == "bash"
    assert "--from-update" in cmd[2]
    assert cmd[4].endswith("packaging/install.sh")
    assert Path(cmd[4]).is_file()
    assert kwargs["start_new_session"] is True


def test_apply_linux_installer_rejects_path_traversal(tmp_path, user_data):
    archive = _make_tarball(
        tmp_path / "ShamsiTrayLinux-evil.tar.gz",
        {"../escape.txt": b"nope"},
    )
    ok, detail = linux_updater.apply_linux_installer(archive, popen=lambda *a, **k: None)
    assert ok is False
    assert "خطا" in detail


def test_apply_linux_installer_rejects_archive_without_install_script(tmp_path, user_data):
    archive = _make_tarball(
        tmp_path / "ShamsiTrayLinux-incomplete.tar.gz",
        {"ShamsiTrayLinux-1.5.1/README.md": b"hi"},
    )
    ok, detail = linux_updater.apply_linux_installer(archive, popen=lambda *a, **k: None)
    assert ok is False
    assert "packaging/install.sh" in detail


def test_apply_linux_installer_launches_self_extracting_script(tmp_path, user_data):
    script = tmp_path / "ShamsiTrayLinux-1.5.1-installer.sh"
    script.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
    launched = []
    ok, detail = linux_updater.apply_linux_installer(
        script, popen=lambda cmd, **kw: launched.append((cmd, kw))
    )
    assert ok is True, detail
    assert launched[0][0] == ["bash", str(script), "--from-update"]
    assert launched[0][1]["start_new_session"] is True


def test_controller_offer_apply_uses_linux_updater_for_tarball(tray, monkeypatch):
    monkeypatch.setattr(controller_module.ConfirmDialog, "ask", staticmethod(lambda *a, **k: True))
    called = []
    monkeypatch.setattr(
        controller_module.linux_updater,
        "apply_linux_installer",
        lambda path: (called.append(path) or (True, "")),
    )
    tray._on_update_downloaded("/tmp/ShamsiTrayLinux-1.5.1.tar.gz", "1.5.1")
    assert called == ["/tmp/ShamsiTrayLinux-1.5.1.tar.gz"]

"""Unit tests for XDG Autostart (.desktop) backend."""
from utils.autostart import XdgAutostart


def test_xdg_autostart_write_read_delete_roundtrip(tmp_path):
    backend = XdgAutostart(value_name="shamsitray.desktop", directory=tmp_path)
    assert backend.read() is None

    cmd = '"/usr/bin/python3" "/opt/shamsitray/run.py"'
    assert backend.write(cmd) is True
    assert backend.entry_path.is_file()
    assert backend.read() == cmd

    content = backend.entry_path.read_text(encoding="utf-8")
    assert "[Desktop Entry]" in content
    assert "Type=Application" in content
    assert f"Exec={cmd}" in content
    assert "X-GNOME-Autostart-enabled=true" in content

    assert backend.delete() is True
    assert not backend.entry_path.exists()
    assert backend.read() is None
    # Deleting an already-absent entry still counts as success.
    assert backend.delete() is True


def test_xdg_autostart_hidden_or_disabled_reads_as_none(tmp_path):
    backend = XdgAutostart(value_name="shamsitray.desktop", directory=tmp_path)
    backend.entry_path.write_text(
        "[Desktop Entry]\nType=Application\nExec=/usr/bin/shamsitray\nHidden=true\n",
        encoding="utf-8",
    )
    assert backend.read() is None

    backend.entry_path.write_text(
        "[Desktop Entry]\nType=Application\nExec=/usr/bin/shamsitray\n"
        "X-GNOME-Autostart-enabled=false\n",
        encoding="utf-8",
    )
    assert backend.read() is None


def test_xdg_autostart_normalizes_plain_names_to_desktop_files(tmp_path):
    backend = XdgAutostart(value_name="ShamsiTray Portable", directory=tmp_path)
    assert backend.entry_path.name == "shamsitray-portable.desktop"

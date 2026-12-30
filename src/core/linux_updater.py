"""
Linux In-App Update Applicator
------------------------------

Applies a verified Linux release artifact downloaded by ``UpdateChecker``:
- ``.tar.gz`` / ``.tgz``: safely extracts the bundle into a temporary directory
  (rejecting path traversal, absolute paths, and escaping symlinks), locates
  ``packaging/install.sh``, and launches it detached with ``--from-update``.
- ``.sh`` / ``.run``: marks the self-extracting installer executable and runs
  it detached with ``--from-update``.

``packaging/install.sh --from-update`` updates ``~/.local/share/shamsitray-app``,
refreshes desktop/GNOME-extension files, stops the running old instance, and
launches the newly installed version (whose first boot clears the pending
installer record and shows the update confirmation notice).
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import stat
import subprocess
import tarfile
import tempfile
from typing import Optional

from config import APP_CONFIG
from utils.logger import setup_logging

logger = setup_logging(__name__)


def is_linux_installer_artifact(path: str | Path) -> bool:
    """True when ``path`` is a Linux archive or installer script we apply directly."""
    lower = str(path).lower()
    return lower.endswith((".tar.gz", ".tgz", ".sh", ".run"))


def _safe_extract_tarball(archive_path: Path, dest_dir: Path) -> None:
    """Extract a tar archive into ``dest_dir``, refusing any path escape."""
    dest_resolved = dest_dir.resolve()
    with tarfile.open(archive_path, "r:*") as tf:
        members = tf.getmembers()
        for member in members:
            member_name = member.name
            if not member_name or member_name.startswith("/") or member_name.startswith("\\"):
                raise ValueError(f"Unsafe absolute archive member: {member_name!r}")
            target = (dest_resolved / member_name).resolve()
            if target != dest_resolved and dest_resolved not in target.parents:
                raise ValueError(f"Unsafe archive path traversal: {member_name!r}")
            if member.issym() or member.islnk():
                link_target = Path(member.linkname)
                if link_target.is_absolute():
                    raise ValueError(f"Unsafe absolute symlink in archive: {member.linkname!r}")
                resolved_link = (target.parent / link_target).resolve()
                if resolved_link != dest_resolved and dest_resolved not in resolved_link.parents:
                    raise ValueError(f"Unsafe escaping symlink in archive: {member.linkname!r}")
        for member in members:
            try:
                tf.extract(member, dest_resolved, filter="data")
            except TypeError:  # Python < 3.12 compatibility fallback
                tf.extract(member, dest_resolved)


def _find_install_script(extract_dir: Path) -> Optional[Path]:
    """Locate ``packaging/install.sh`` at the root or inside a single top-level dir."""
    direct = extract_dir / "packaging" / "install.sh"
    if direct.is_file():
        return direct
    entries = [p for p in extract_dir.iterdir() if p.is_dir()]
    if len(entries) == 1:
        nested = entries[0] / "packaging" / "install.sh"
        if nested.is_file():
            return nested
    return None


def _update_log_path() -> Path:
    log_dir = APP_CONFIG.USER_DATA_DIR / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir / "update-install.log"


def apply_linux_installer(
    path: str | Path,
    *,
    popen=subprocess.Popen,
) -> tuple[bool, str]:
    """Launch a verified Linux release tarball or self-extracting installer.

    Returns ``(ok, error_detail)``. On success the installer runs detached in a
    new session so it survives when ``install.sh`` stops the old app process.
    """
    artifact = Path(path)
    if not artifact.is_file():
        return (False, f"فایل بروزرسانی پیدا نشد: {artifact}")

    lower = artifact.name.lower()
    if lower.endswith((".tar.gz", ".tgz")):
        tmp_dir = Path(tempfile.mkdtemp(prefix="shamsitray-update-"))
        try:
            _safe_extract_tarball(artifact, tmp_dir)
            install_sh = _find_install_script(tmp_dir)
            if install_sh is None:
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return (False, "اسکریپت نصب (packaging/install.sh) در بسته بروزرسانی پیدا نشد.")
            os.chmod(install_sh, stat.S_IRWXU)
        except Exception as e:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            logger.error("Failed to prepare Linux update archive %s: %s", artifact, e)
            return (False, f"خطا در استخراج بسته بروزرسانی: {e}")

        cmd = [
            "bash",
            "-c",
            'bash "$1" --from-update; rc=$?; rm -rf "$2"; exit "$rc"',
            "_",
            str(install_sh),
            str(tmp_dir),
        ]
        cleanup_dir: Optional[Path] = tmp_dir
    elif lower.endswith((".sh", ".run")):
        try:
            os.chmod(artifact, stat.S_IRWXU)
        except OSError as e:
            logger.warning("Could not chmod installer %s: %s", artifact, e)
        cmd = ["bash", str(artifact), "--from-update"]
        cleanup_dir = None
    else:
        return (False, f"فرمت فایل بروزرسانی پشتیبانی نمی‌شود: {artifact.name}")

    try:
        log_path = _update_log_path()
        with open(log_path, "ab") as log_fh:
            popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=log_fh,
                stderr=subprocess.STDOUT,
                start_new_session=True,
                close_fds=True,
            )
        logger.info("Launched detached Linux updater for %s (log: %s)", artifact, log_path)
        return (True, "")
    except OSError as e:
        if cleanup_dir is not None:
            shutil.rmtree(cleanup_dir, ignore_errors=True)
        logger.error("Failed to launch Linux updater for %s: %s", artifact, e)
        return (False, f"اجرای نصب‌کننده با خطا مواجه شد: {e}")

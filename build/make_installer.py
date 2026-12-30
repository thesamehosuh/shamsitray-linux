"""
Linux Release Artifact & Self-Extracting Installer Builder
----------------------------------------------------------

Produces all release artifacts for ShamsiTray Linux into ``dist/``:
- ``ShamsiTrayLinux-<version>.tar.gz``: full release bundle (used by the
  in-app updater, manual installs, and bootstrap.sh).
- ``ShamsiTrayLinux-<version>-installer.sh``: single-file self-extracting
  Linux installer with embedded tarball and SHA-256 verification.
- ``PKGBUILD``: ready-to-build Arch Linux PKGBUILD with matching pkgver.
- ``SHA256SUMS.txt``: SHA-256 digests of the release tarball and installer.
- ``update.json``: static update feed read by ShamsiTray's UpdateChecker.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
import sys
import tarfile

ROOT = Path(__file__).resolve().parent.parent

INCLUDE_PATHS = (
    "src",
    "assets",
    "packaging",
    "run.py",
    "requirements.txt",
    "pyproject.toml",
    "LICENSE",
    "README.md",
    "README.fa.md",
)

SELF_EXTRACTING_HEADER = """#!/usr/bin/env bash
set -euo pipefail

# ShamsiTray Linux __VERSION__ — self-extracting installer
# Usage: bash ShamsiTrayLinux-__VERSION__-installer.sh [--no-launch] [--no-tray-setup]
EXPECTED_SHA256="__TARBALL_SHA256__"

TMP_DIR="$(mktemp -d /tmp/shamsitray-installer-XXXXXX)"
trap 'rm -rf "${TMP_DIR}"' EXIT

ARCHIVE="${TMP_DIR}/ShamsiTrayLinux-__VERSION__.tar.gz"
PAYLOAD_LINE="$(awk '/^__SHAMSITRAY_PAYLOAD_BELOW__$/{print NR + 1; exit 0}' "$0")"
if [ -z "${PAYLOAD_LINE}" ]; then
    echo "Error: Embedded installer payload is missing." >&2
    exit 1
fi

tail -n "+${PAYLOAD_LINE}" "$0" | base64 -d > "${ARCHIVE}"

if command -v sha256sum >/dev/null 2>&1; then
    ACTUAL_SHA256="$(sha256sum "${ARCHIVE}" | awk '{print $1}')"
    if [ "${ACTUAL_SHA256}" != "${EXPECTED_SHA256}" ]; then
        echo "Error: Installer payload checksum mismatch!" >&2
        exit 1
    fi
fi

tar -xzf "${ARCHIVE}" -C "${TMP_DIR}"
bash "${TMP_DIR}/ShamsiTrayLinux-__VERSION__/packaging/install.sh" "$@"
exit 0
__SHAMSITRAY_PAYLOAD_BELOW__
"""


def _read_config_version() -> str:
    text = (ROOT / "src" / "config.py").read_text(encoding="utf-8")
    m = re.search(r'^\s*APP_VERSION\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if not m:
        raise RuntimeError("Could not find APP_VERSION in src/config.py")
    return m.group(1).strip()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _ignore_junk(_dir: str, names: list[str]) -> set[str]:
    return {
        n for n in names
        if n == "__pycache__" or n.endswith((".pyc", ".pyo")) or n == ".DS_Store"
    }


def build_artifacts(
    version: str,
    out_dir: Path,
    notes: str = "",
) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    stage_name = f"ShamsiTrayLinux-{version}"
    stage_dir = out_dir / stage_name
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True)

    for rel in INCLUDE_PATHS:
        src = ROOT / rel
        dst = stage_dir / rel
        if src.is_dir():
            shutil.copytree(src, dst, ignore=_ignore_junk)
        elif src.is_file():
            shutil.copy2(src, dst)

    (stage_dir / "version.txt").write_text(f"{version}\n", encoding="utf-8")

    # 1. Tarball
    tar_path = out_dir / f"{stage_name}.tar.gz"
    with tarfile.open(tar_path, "w:gz") as tf:
        tf.add(stage_dir, arcname=stage_name)
    shutil.rmtree(stage_dir)

    tar_sha = _sha256_file(tar_path)
    tar_size = tar_path.stat().st_size

    # 2. Single-file self-extracting installer (.sh)
    installer_path = out_dir / f"{stage_name}-installer.sh"
    header = (
        SELF_EXTRACTING_HEADER
        .replace("__VERSION__", version)
        .replace("__TARBALL_SHA256__", tar_sha)
    )
    b64_payload = base64.encodebytes(tar_path.read_bytes()).decode("ascii")
    installer_path.write_text(header + b64_payload, encoding="utf-8")
    installer_path.chmod(stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
    installer_sha = _sha256_file(installer_path)

    # 3. Arch PKGBUILD copy
    pkgbuild_src = (ROOT / "packaging" / "arch" / "PKGBUILD").read_text(encoding="utf-8")
    pkgbuild_text = re.sub(r"^pkgver=.*$", f"pkgver={version}", pkgbuild_src, count=1, flags=re.MULTILINE)
    pkgbuild_out = out_dir / "PKGBUILD"
    pkgbuild_out.write_text(pkgbuild_text, encoding="utf-8")

    # 4. SHA256SUMS.txt
    sums_path = out_dir / "SHA256SUMS.txt"
    sums_path.write_text(
        f"{tar_sha}  {tar_path.name}\n{installer_sha}  {installer_path.name}\n",
        encoding="utf-8",
    )

    # 5. update.json static feed
    feed_notes = notes.strip() or f"### Release v{version}\n\n- Linux release bundle and installer.\n"
    feed_path = out_dir / "update.json"
    feed_payload = {
        "schema": 1,
        "tag": f"v{version}",
        "notes": feed_notes + ("\n" if not feed_notes.endswith("\n") else ""),
        "assets": [
            {
                "name": tar_path.name,
                "size": tar_size,
                "sha256": tar_sha,
            }
        ],
    }
    feed_path.write_text(json.dumps(feed_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "tarball": tar_path,
        "installer": installer_path,
        "pkgbuild": pkgbuild_out,
        "checksums": sums_path,
        "update_json": feed_path,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build ShamsiTray Linux release tarball & installer.")
    parser.add_argument("--version", default="", help="Override version (defaults to APP_VERSION)")
    parser.add_argument("--out-dir", default=str(ROOT / "dist"), help="Output directory (default: dist/)")
    parser.add_argument("--notes-file", default="", help="Optional Markdown file with release notes")
    args = parser.parse_args(argv)

    version = (args.version or _read_config_version()).lstrip("v")
    notes = ""
    if args.notes_file:
        notes = Path(args.notes_file).read_text(encoding="utf-8")
    artifacts = build_artifacts(version=version, out_dir=Path(args.out_dir), notes=notes)
    for label, path in artifacts.items():
        print(f"Built {label}: {path} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

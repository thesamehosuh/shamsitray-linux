"""
Version Consistency Gate
------------------------
Checks that APP_VERSION in src/config.py matches pyproject.toml and
packaging/arch/PKGBUILD before cutting a release.
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent

CONFIG_FILE = ROOT / "src" / "config.py"
PYPROJECT_FILE = ROOT / "pyproject.toml"
PKGBUILD_FILE = ROOT / "packaging" / "arch" / "PKGBUILD"


def _extract(path: Path, pattern: str, label: str) -> str:
    text = path.read_text(encoding="utf-8")
    match = re.search(pattern, text, re.MULTILINE)
    if not match:
        raise ValueError(f"Could not find {label} in {path}")
    return match.group(1).strip()


def main() -> int:
    config_ver = _extract(CONFIG_FILE, r'^\s*APP_VERSION\s*=\s*"([^"]+)"', "APP_VERSION")
    pyproject_ver = _extract(PYPROJECT_FILE, r'^version\s*=\s*"([^"]+)"', "pyproject version")
    pkgbuild_ver = _extract(PKGBUILD_FILE, r'^pkgver=([^\s]+)', "PKGBUILD pkgver")

    mismatches = []
    if pyproject_ver != config_ver:
        mismatches.append(f"pyproject.toml ({pyproject_ver}) != src/config.py ({config_ver})")
    if pkgbuild_ver != config_ver:
        mismatches.append(f"packaging/arch/PKGBUILD ({pkgbuild_ver}) != src/config.py ({config_ver})")

    if mismatches:
        for line in mismatches:
            print(f"VERSION MISMATCH: {line}", file=sys.stderr)
        return 1

    print(f"Version check passed: {config_ver}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

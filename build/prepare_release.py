"""
Conventional Commits Release Helper
-----------------------------------

Computes the next semantic version and categorized release notes from git
history using Conventional Commits, and optionally updates version files
(``src/config.py``, ``pyproject.toml``, ``packaging/arch/PKGBUILD``) in lockstep.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
# Last upstream Windows commit before the Linux-only fork began (ShamsiTray v1.4.1).
LINUX_FORK_BASE = "086e072"

CONVENTIONAL_RE = re.compile(
    r"^(?P<type>feat|fix|perf|refactor|docs|test|style|build|ci|chore|revert)"
    r"(?P<scope>\([^)]*\))?(?P<breaking>!)?:\s*(?P<desc>.+)$",
    re.IGNORECASE,
)
SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


def read_current_version() -> str:
    text = (ROOT / "src" / "config.py").read_text(encoding="utf-8")
    m = re.search(r'^\s*APP_VERSION\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if not m:
        raise RuntimeError("Could not locate APP_VERSION in src/config.py")
    return m.group(1).strip()


def latest_tag(exclude_tag: str = "") -> str:
    res = subprocess.run(
        ["git", "-C", str(ROOT), "tag", "--list", "v*", "--sort=-v:refname"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return ""
    for line in res.stdout.splitlines():
        tag = line.strip()
        if tag and tag != exclude_tag:
            return tag
    return ""


def _has_commit(rev: str) -> bool:
    res = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode == 0


def commits_since(tag: str) -> list[tuple[str, str]]:
    if tag:
        rev_range = f"{tag}..HEAD"
    elif _has_commit(LINUX_FORK_BASE):
        rev_range = f"{LINUX_FORK_BASE}..HEAD"
    else:
        rev_range = "HEAD"
    res = subprocess.run(
        ["git", "-C", str(ROOT), "log", rev_range, "--format=%s%x1f%b%x1e"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return []
    items = []
    for record in res.stdout.split("\x1e"):
        record = record.strip()
        if not record:
            continue
        subject, _, body = record.partition("\x1f")
        subject = subject.strip()
        if subject and not subject.startswith("chore(release):"):
            items.append((subject, body.strip()))
    return items


def compute_next_version(current: str, commits: list[tuple[str, str]], bump: str = "auto") -> str:
    m = SEMVER_RE.match(current)
    if not m:
        raise ValueError(f"Non-SemVer current version: {current!r}")
    major, minor, patch = (int(m.group(1)), int(m.group(2)), int(m.group(3)))

    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    if bump == "patch":
        return f"{major}.{minor}.{patch + 1}"

    level = "patch"
    for subject, body in commits:
        cm = CONVENTIONAL_RE.match(subject)
        if "BREAKING CHANGE:" in body or (cm and cm.group("breaking")):
            level = "major"
            break
        if cm and cm.group("type").lower() == "feat":
            level = "minor"
    if level == "major":
        return f"{major + 1}.0.0"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def format_release_notes(version: str, commits: list[tuple[str, str]]) -> str:
    breaking: list[str] = []
    features: list[str] = []
    fixes: list[str] = []
    improvements: list[str] = []
    other: list[str] = []

    for subject, body in commits:
        cm = CONVENTIONAL_RE.match(subject)
        if "BREAKING CHANGE:" in body or (cm and cm.group("breaking")):
            breaking.append(f"- {subject}")
            continue
        if not cm:
            other.append(f"- {subject}")
            continue
        kind = cm.group("type").lower()
        if kind == "feat":
            features.append(f"- {subject}")
        elif kind == "fix":
            fixes.append(f"- {subject}")
        elif kind in ("perf", "refactor", "style"):
            improvements.append(f"- {subject}")
        else:
            other.append(f"- {subject}")

    sections: list[str] = []
    if version == "1.0.0":
        sections.append(
            "Initial Linux release, based on "
            "[ShamsiTray v1.4.1](https://github.com/ShamsiTray/ShamsiTray/releases/tag/v1.4.1) for Windows."
        )
    if breaking:
        sections.append("### Breaking Changes\n\n" + "\n".join(breaking))
    if features:
        sections.append("### Features\n\n" + "\n".join(features))
    if fixes:
        sections.append("### Bug Fixes\n\n" + "\n".join(fixes))
    if improvements:
        sections.append("### Improvements\n\n" + "\n".join(improvements))
    if other:
        sections.append("### Maintenance & Packaging\n\n" + "\n".join(other))
    if not sections:
        sections.append(f"### ShamsiTray Linux v{version}\n\n- Linux release and installer bundle.")
    return "\n\n".join(sections) + "\n"


def write_version_files(version: str) -> None:
    targets = (
        (ROOT / "src" / "config.py", r'^(\s*APP_VERSION\s*=\s*")([^"]+)(")', rf"\g<1>{version}\g<3>"),
        (ROOT / "pyproject.toml", r'^(version\s*=\s*")([^"]+)(")', rf"\g<1>{version}\g<3>"),
        (ROOT / "packaging" / "arch" / "PKGBUILD", r"^(pkgver=)([^\s]+)", rf"\g<1>{version}"),
    )
    for path, pattern, repl in targets:
        text = path.read_text(encoding="utf-8")
        updated, count = re.subn(pattern, repl, text, count=1, flags=re.MULTILINE)
        if count != 1:
            raise RuntimeError(f"Could not update version in {path}")
        path.write_text(updated, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prepare Conventional Commits release version & notes.")
    parser.add_argument("--version", default="", help="Explicit target version (e.g. 1.5.1)")
    parser.add_argument(
        "--bump",
        choices=("auto", "major", "minor", "patch", "none"),
        default="auto",
        help="How to compute the version when --version is omitted",
    )
    parser.add_argument("--exclude-tag", default="", help="Tag to exclude when finding previous tag")
    parser.add_argument("--write-version", action="store_true", help="Write bumped version to config/pyproject/PKGBUILD")
    parser.add_argument("--notes-out", default="", help="Path to write generated Markdown release notes")
    parser.add_argument("--github-output", default="", help="Optional GITHUB_OUTPUT path")
    args = parser.parse_args(argv)

    current = read_current_version()
    prev_tag = latest_tag(exclude_tag=args.exclude_tag)
    commits = commits_since(prev_tag)

    if args.version:
        target_version = args.version.lstrip("v")
        if not SEMVER_RE.match(target_version):
            raise SystemExit(f"Invalid SemVer version: {args.version!r}")
    elif args.bump == "none":
        target_version = current
    else:
        target_version = compute_next_version(current, commits, bump=args.bump)

    notes = format_release_notes(target_version, commits)

    if args.write_version:
        write_version_files(target_version)

    if args.notes_out:
        out_path = Path(args.notes_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(notes, encoding="utf-8")

    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as fh:
            fh.write(f"version={target_version}\n")
            fh.write(f"tag=v{target_version}\n")
            fh.write(f"previous_tag={prev_tag}\n")

    print(f"Prepared release v{target_version} (previous tag: {prev_tag or 'none'}, commits: {len(commits)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

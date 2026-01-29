#!/usr/bin/env python3
"""
commitlog — Generate a clean CHANGELOG.md from git history.

Works with Conventional Commits (feat:, fix:, docs:, etc.) but degrades
gracefully for any commit style. Groups by version tags or date ranges.

Zero dependencies.
"""

import argparse
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime
from typing import Dict, List, Optional, Tuple


# ── Conventional Commit types ──────────────────────────────────────────────

TYPE_MAP = {
    "feat":     "✨ Features",
    "fix":      "🐛 Bug Fixes",
    "docs":     "📝 Documentation",
    "style":    "💄 Styling",
    "refactor": "♻️  Refactoring",
    "perf":     "⚡ Performance",
    "test":     "✅ Tests",
    "build":    "📦 Build",
    "ci":       "🔧 CI",
    "chore":    "🏗️  Chores",
    "revert":   "⏪ Reverts",
}

CC_RE = re.compile(
    r"^(?P<type>[a-z]+)"           # type
    r"(?:\((?P<scope>[^)]+)\))?"   # optional (scope)
    r"(?P<breaking>!)?"            # optional ! for breaking
    r":\s*(?P<desc>.+)$",          # : description
    re.IGNORECASE,
)


# ── Git helpers ────────────────────────────────────────────────────────────

def run_git(args: List[str]) -> Optional[str]:
    try:
        r = subprocess.run(
            ["git"] + args, capture_output=True, text=True, check=True
        )
        return r.stdout.strip()
    except subprocess.CalledProcessError:
        return None


def get_tags() -> List[Tuple[str, str, str]]:
    """Return [(tag, commit_hash, date)] sorted newest first."""
    out = run_git([
        "tag", "-l", "--sort=-creatordate",
        "--format=%(refname:short)\t%(objectname:short)\t%(creatordate:short)"
    ])
    if not out:
        return []
    tags = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            tags.append((parts[0], parts[1], parts[2] if len(parts) > 2 else ""))
    return tags


def get_commits(from_ref: Optional[str] = None, to_ref: str = "HEAD") -> List[Dict]:
    """Get commits between two refs."""
    range_spec = f"{from_ref}..{to_ref}" if from_ref else to_ref
    out = run_git([
        "log", range_spec, "--pretty=format:%H\t%h\t%s\t%an\t%aI"
    ])
    if not out:
        return []

    commits = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 5:
            continue
        commits.append({
            "hash": parts[0],
            "short": parts[1],
            "subject": parts[2],
            "author": parts[3],
            "date": parts[4][:10],
        })
    return commits


# ── Parser ─────────────────────────────────────────────────────────────────

def parse_commit(subject: str) -> Dict:
    """Parse a commit subject into structured data."""
    m = CC_RE.match(subject)
    if m:
        return {
            "type": m.group("type").lower(),
            "scope": m.group("scope") or "",
            "breaking": bool(m.group("breaking")),
            "description": m.group("desc").strip(),
            "conventional": True,
        }
    return {
        "type": "other",
        "scope": "",
        "breaking": False,
        "description": subject.strip(),
        "conventional": False,
    }


def group_commits(commits: List[Dict]) -> Dict[str, List[Dict]]:
    """Group commits by type."""
    groups: Dict[str, List[Dict]] = defaultdict(list)
    for c in commits:
        parsed = parse_commit(c["subject"])
        c.update(parsed)
        groups[c["type"]].append(c)
    return dict(groups)


# ── Formatter ──────────────────────────────────────────────────────────────

def format_section(version: str, date: str, commits: List[Dict]) -> str:
    """Format a version section."""
    lines = [f"## {version} ({date})", ""]

    groups = group_commits(commits)

    # Breaking changes first
    breaking = [c for c in commits if c.get("breaking")]
    if breaking:
        lines.append("### 🚨 Breaking Changes")
        lines.append("")
        for c in breaking:
            scope = f"**{c['scope']}:** " if c.get("scope") else ""
            lines.append(f"- {scope}{c['description']} ({c['short']})")
        lines.append("")

    # Conventional types in order
    for type_key, type_label in TYPE_MAP.items():
        if type_key in groups:
            entries = [c for c in groups[type_key] if not c.get("breaking")]
            if entries:
                lines.append(f"### {type_label}")
                lines.append("")
                for c in entries:
                    scope = f"**{c['scope']}:** " if c.get("scope") else ""
                    lines.append(f"- {scope}{c['description']} ({c['short']})")
                lines.append("")

    # Non-conventional commits
    if "other" in groups:
        entries = groups["other"]
        if entries:
            lines.append("### Other")
            lines.append("")
            for c in entries:
                lines.append(f"- {c['description']} ({c['short']})")
            lines.append("")

    return "\n".join(lines)


def generate_changelog(max_versions: int = 0) -> str:
    """Generate full changelog."""
    tags = get_tags()
    lines = ["# Changelog", "", "All notable changes to this project.", ""]

    if not tags:
        # No tags — just dump all commits grouped by date
        commits = get_commits()
        if not commits:
            return "# Changelog\n\nNo commits yet.\n"
        date = commits[0]["date"] if commits else datetime.now().strftime("%Y-%m-%d")
        lines.append(format_section("Unreleased", date, commits))
    else:
        # Unreleased (HEAD..latest tag)
        unreleased = get_commits(from_ref=tags[0][0])
        if unreleased:
            lines.append(format_section("Unreleased", datetime.now().strftime("%Y-%m-%d"), unreleased))

        # Each tag pair
        limit = len(tags) if max_versions == 0 else min(max_versions, len(tags))
        for i in range(limit):
            tag_name, _, tag_date = tags[i]
            from_ref = tags[i + 1][0] if i + 1 < len(tags) else None
            commits = get_commits(from_ref=from_ref, to_ref=tag_name)
            if commits:
                lines.append(format_section(tag_name, tag_date or commits[0]["date"], commits))

    return "\n".join(lines)


# ── CLI ────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        prog="commitlog",
        description="Generate CHANGELOG.md from git history",
    )
    ap.add_argument("-o", "--output", default=None,
                    help="Output file (default: stdout)")
    ap.add_argument("-n", "--versions", type=int, default=0,
                    help="Max number of versions to include (0 = all)")
    ap.add_argument("--prepend", action="store_true",
                    help="Prepend to existing CHANGELOG.md instead of overwriting")

    args = ap.parse_args()

    changelog = generate_changelog(max_versions=args.versions)

    if args.output:
        if args.prepend and Path(args.output).exists():
            existing = Path(args.output).read_text()
            # Remove old header
            existing = re.sub(r"^# Changelog\n+.*?(?=\n## )", "", existing, flags=re.DOTALL)
            changelog = changelog.rstrip() + "\n\n" + existing.strip() + "\n"

        with open(args.output, "w") as f:
            f.write(changelog)
        print(f"✅ Written to {args.output}")
    else:
        print(changelog)


# Need this import for --prepend
from pathlib import Path

if __name__ == "__main__":
    main()

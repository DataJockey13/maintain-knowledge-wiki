#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ruamel.yaml>=0.18.16,<0.19"]
# ///
"""Check for a workflow migration. Only --claim records a local offer."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

from migrate_knowledge import missing_knowledge_index, plan_policies, read_index


# Identify the actual migration, independent of the installed patch release.
TARGET = "knowledge-0.7"


def project_key(project: Path) -> str:
    """Share a notice across linked worktrees, but distinguish wikis in a monorepo."""
    identity = os.fsencode(project)
    try:
        result = subprocess.run(
            ["git", "-C", str(project), "rev-parse", "--git-common-dir", "--show-prefix"],
            capture_output=True, timeout=5,
        )
        lines = result.stdout.splitlines()
        if result.returncode == 0 and len(lines) == 2:
            common = (project / os.fsdecode(lines[0])).resolve()
            identity = os.fsencode(common) + b"\0" + lines[1]
    except (OSError, subprocess.TimeoutExpired):
        pass  # A non-Git project needs only its canonical path.
    return hashlib.sha256(identity).hexdigest()


def offer_status(project: Path, claim: bool) -> str:
    state = Path(os.environ.get("XDG_STATE_HOME", ""))
    if not state.is_absolute():
        state = Path.home() / ".local" / "state"
    folder = (state / "maintain-knowledge-wiki" / "offers" / TARGET).resolve()
    if folder.is_relative_to(project):
        raise ValueError("Local offer state must be outside the project")
    marker = folder / project_key(project)
    if not claim:
        return "already-offered" if marker.exists() else "available"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        # Exclusive creation selects a single sender even in simultaneous chats.
        with marker.open("xb"):
            pass
    except FileExistsError:
        return "already-offered"
    return "claimed"


def check(project: Path, claim: bool, legacy: list[str]) -> dict:
    if not (project / "wiki.md").is_file() or not (project / "wiki/index.md").is_file():
        return {"status": "not-applicable"}
    _, version = read_index(project)
    changes, custom = plan_policies(project, version)
    if set(legacy) - set(custom):
        raise ValueError("Confirm only customized policies listed for review")
    policies = [change.path.name for change in changes] + legacy
    missing = missing_knowledge_index(project)
    review = [name for name in custom if name not in legacy]
    status = "review" if review else "current"
    if policies or missing:
        status = offer_status(project, claim)
    return {
        "status": status, "target": TARGET, "okf_version": version,
        "missing_index": missing, "legacy_policies": policies, "review": review,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", type=Path)
    parser.add_argument("--claim", action="store_true",
                        help="Reserve the one-time offer immediately before displaying it")
    parser.add_argument("--legacy-policy", metavar="FILE", action="append", default=[],
                        help="Identify a reviewed custom policy that blocks conversation knowledge")
    args = parser.parse_args()
    try:
        result = check(args.project_root.expanduser().resolve(), args.claim, args.legacy_policy)
    except (OSError, ValueError, RuntimeError, SystemExit) as error:
        # A failed advisory check must never block the original task or trigger setup.
        result = {"status": "unavailable", "reason": str(error)}
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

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


# Keep previous 0.7 notices valid. One combined notice covers both steps.
FORMAT = "okf-0.3"
KNOWLEDGE = "knowledge-0.7"
COMBINED = f"{FORMAT}+{KNOWLEDGE}"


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


def offer_status(project: Path, steps: list[str], claim: bool) -> tuple[str, list[str]]:
    state = Path(os.environ.get("XDG_STATE_HOME", ""))
    if not state.is_absolute():
        state = Path.home() / ".local" / "state"
    base = state / "maintain-knowledge-wiki" / "offers"
    key = project_key(project)
    if (base / COMBINED / key).exists():
        return "already-offered", []
    pending = [step for step in steps if not (base / step / key).exists()]
    if not pending:
        return "already-offered", []
    folder = (base / "+".join(pending)).resolve()
    if folder.is_relative_to(project):
        raise ValueError("Local offer state must be outside the project")
    marker = folder / key
    if not claim:
        return "available", pending
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        # Exclusive creation selects a single sender even in simultaneous chats.
        with marker.open("xb"):
            pass
    except FileExistsError:
        return "already-offered", []
    return "claimed", pending


def check(project: Path, claim: bool, legacy: list[str]) -> dict:
    if not (project / "wiki.md").is_file() or not (project / "wiki/index.md").is_file():
        return {"status": "not-applicable"}
    _, version = read_index(project)
    changes, custom = plan_policies(project, version)
    if set(legacy) - set(custom):
        raise ValueError("Confirm only customized policies listed for review")
    policies = [change.path.name for change in changes if change.knowledge_change] + legacy
    format_policies = [change.path.name for change in changes if change.format_change]
    missing = missing_knowledge_index(project)
    review = [name for name in custom if name not in legacy]
    status = "review" if review else "current"
    steps = [FORMAT] if version == "0.2" else []
    if policies or missing:
        steps.append(KNOWLEDGE)
    offer = []
    if steps:
        status, offer = offer_status(project, steps, claim)
    return {
        "status": status, "target": "+".join(steps) or None, "okf_version": version,
        "steps": steps, "offer": offer, "format_policies": format_policies,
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

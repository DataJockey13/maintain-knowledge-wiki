#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ruamel.yaml>=0.18.16,<0.19"]
# ///
"""Preview or apply an in-place migration of an OKF 0.2 wiki to 0.3."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import stat
import tempfile
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from okf import Document, RESERVED, classify_path, field, markdown_files, path_fields


SKILL = Path(__file__).resolve().parent.parent
# Exact policy shipped with skill 0.5.0. Customized policies stay project-owned.
LEGACY_POLICY_HASH = "45c4daf8b9ad6dff9b66b2c27d19e25228c1f9a86c97e8a1205cd66a384a859c"
# Same stock OKF 0.2 rules after enabling the 0.7 knowledge workflow.
LEGACY_KNOWLEDGE_HASH = "de1abd6acb1ea9675a7f9a816fecb94423b16d2c95a1e7088c7e790f06688f2a"
WIKI_06 = "b15b028d4470e95a45a298f6270dd98cfde36f4be567366029f558bfc067cc80"
DATE_HEADING = re.compile(r"## \d{4}-\d{2}-\d{2}")


@dataclass
class Change:
    path: Path
    before: bytes | None
    after: bytes


def add_log_entry(text: str, skill_version: str, subject: str = "OKF 0.2 → 0.3") -> str:
    newline = "\r\n" if "\r\n" in text else "\n"
    line = f"* **Migration**: {subject} (maintain-knowledge-wiki {skill_version})."
    if line in text.splitlines():
        return text
    heading = f"## {date.today().isoformat()}"
    lines = text.splitlines(keepends=True)
    insertion = None
    for number, content in enumerate(lines):
        candidate = content.rstrip()
        if insertion is None and DATE_HEADING.fullmatch(candidate) and candidate < heading:
            insertion = number
        if candidate == heading:
            next_line = number + 1
            while next_line < len(lines) and not lines[next_line].strip():
                next_line += 1
            lines[number] = lines[number].rstrip("\r\n") + newline
            lines.insert(next_line, line + newline)
            return "".join(lines)
    if insertion is not None:
        lines.insert(insertion, heading + newline * 2 + line + newline * 2)
        return "".join(lines)
    return text.rstrip("\r\n") + newline * 2 + heading + newline * 2 + line + newline


def plan_paths(bundle: Path, path: Path, document: Document, problems: list[str], notes: list[str]):
    edits = []
    relative = path.relative_to(bundle)
    for entry in path_fields(document.mapping):
        value = entry.node.value
        result = classify_path(bundle, path, value, okf_version="0.2", allows_scope=entry.allows_scope)
        label = f"{relative}: {entry.name} {value!r}"
        if result == "unresolved-legacy":
            problems.append(f"{label}: target not found; specify its path with /, ./ or ../")
        elif result == "legacy":
            if entry.anchored or path.is_symlink():
                problems.append(f"{label}: update the shared YAML value or symlinked file manually")
                continue
            try:
                edits.append(document.scalar_edit(entry.node, "/" + value))
                notes.append(f"{label} → /{value}")
            except ValueError as error:
                problems.append(f"{label}: {error}")
    return edits


def merge_workflow(text: str, workflow: str) -> str:
    """Combine the format and workflow sections of known stock policies."""
    for start, stop in (
        ("# Anweisungen", "## 3. Format:"),
        ("### 4.3 Interne", "## 5. Erzeugung"),
        ("## 8. Arbeitsabläufe", "## 9. Umgang"),
        ("Nach jeder schreibenden Wiki-Aufgabe", "## 12. Entscheidungsprinzipien"),
    ):
        section = workflow[workflow.index(start):workflow.index(stop)]
        text = text[:text.index(start)] + section + text[text.index(stop):]
    return text


def format_only_policy(template: str, old: str) -> str:
    """Retain the decisions-only workflow when only OKF was authorized."""
    text = merge_workflow(template, old)
    # Section 4.3 changed in both releases. Restore the 0.6 wording.
    start = text.index("- Lokale Quellenpfade")
    stop = text.index("## 5. Erzeugung")
    text = text[:start] + (
        "- Originale außerhalb von `wiki/` sind externe Quellen. Ein OKF-Reader öffnet\n"
        "  solche Pfade nicht über das lokale Dateisystem. Der Projektworkflow nutzt\n"
        "  `sources/` und das Quellenmanifest direkt. Änderungen an Entscheidungsquellen\n"
        "  bleiben über Manifest und Entscheidungs-Log nachvollziehbar.\n\n"
    ) + text[stop:]
    if hashlib.sha256(text.encode()).hexdigest() != WIKI_06:
        raise ValueError("Check the 0.6 policy before applying a format-only migration")
    return text


def plan_format_policy(project: Path, policy_reviewed: bool):
    """Review wiki.md for a standalone format migration."""
    changes, problems, notes = [], [], []
    policy = project / "wiki.md"
    if policy.is_symlink() and not policy_reviewed:
        problems.append("wiki.md is a symlink. Review its rules for 0.3 and use --policy-reviewed.")
    elif not policy.is_symlink() and policy.is_file():
        before = policy.read_bytes()
        template = (SKILL / "assets/boilerplate/wiki.md").read_text(encoding="utf-8")
        text = before.decode("utf-8").replace("\r\n", "\n")
        digest = hashlib.sha256(text.encode()).hexdigest()
        if digest in {LEGACY_POLICY_HASH, LEGACY_KNOWLEDGE_HASH}:
            if digest == LEGACY_POLICY_HASH:
                template = format_only_policy(template, text)
            if b"\r\n" in before:
                template = template.replace("\n", "\r\n")
            changes.append(Change(policy, before, template.encode()))
            notes.append("wiki.md: update OKF 0.2 rules to 0.3 and retain the current workflow.")
        elif text != template and digest != WIKI_06 and not policy_reviewed:
            problems.append("wiki.md is customized. Check its rules for OKF 0.3, then use --policy-reviewed.")
    return changes, problems, notes


def plan_format(bundle: Path, root_index: Document):
    """Plan all OKF data changes. The caller handles project policies."""
    changes, problems, notes = [], [], []
    index = bundle / "index.md"
    if root_index.version() != "0.2":
        raise ValueError("Format migration requires a declared OKF 0.2 wiki")

    for path in markdown_files(bundle):
        if path == index:
            continue
        try:
            before = path.read_bytes()
            document = Document.parse(before.decode("utf-8"))
        except (OSError, ValueError) as error:
            problems.append(f"{path.relative_to(bundle)}: {error}")
            continue
        if path.name in RESERVED and document.mapping is not None:
            problems.append(f"{path.relative_to(bundle)}: only the root index may have frontmatter")
        if path.name in RESERVED or not document.is_concept():
            continue
        edits = plan_paths(bundle, path, document, problems, notes)
        if edits:
            text = document.text
            for start, end, replacement in sorted(edits, reverse=True):
                text = text[:start] + replacement + text[end:]
            changes.append(Change(path, before, text.encode("utf-8")))

    log = bundle / "log.md"
    if log.is_symlink():
        problems.append("log.md is a symlink. Use a regular bundle log before migration.")
    else:
        before = log.read_bytes() if log.exists() else None
        text = before.decode("utf-8") if before is not None else "# Wiki Update Log\n"
        skill_version = (SKILL / "VERSION").read_text(encoding="utf-8").strip()
        after = add_log_entry(text, skill_version).encode("utf-8")
        if after != before:
            changes.append(Change(log, before, after))

    version = field(root_index.mapping, "okf_version")
    start, end, replacement = root_index.scalar_edit(version, "0.3")
    text = root_index.text[:start] + replacement + root_index.text[end:]
    changes.append(Change(index, root_index.text.encode("utf-8"), text.encode("utf-8")))
    return changes, problems, notes


def current_bytes(path: Path) -> bytes | None:
    if path.is_symlink():
        raise OSError(f"Refusing to overwrite symlink: {path}")
    if path.exists() and not path.is_file():
        raise OSError(f"Expected regular file: {path}")
    return path.read_bytes() if path.exists() else None


def replace_bytes(path: Path, content: bytes | None) -> None:
    if content is None:
        path.unlink()
        return
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o644
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(content)
            handle.close()
            temporary.chmod(mode)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def apply_changes(bundle: Path, changes: Iterable[Change]) -> None:
    lock = bundle / ".okf-migration.lock"
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise OSError(f"Migration lock exists. Check for an active or interrupted migration: {lock}") from error
    applied = []
    created_dirs = []
    try:
        for change in changes:
            missing = []
            for parent in change.path.parents:
                if parent == bundle.parent:
                    break
                if parent.is_symlink():
                    raise OSError(f"Refusing to write through symlink: {parent}")
                if not parent.exists():
                    missing.append(parent)
            for directory in reversed(missing):
                directory.mkdir()
                created_dirs.append(directory)
            if current_bytes(change.path) != change.before:
                raise OSError(f"Changed during migration: {change.path}")
            replace_bytes(change.path, change.after)
            applied.append(change)
    except (Exception, KeyboardInterrupt, SystemExit):
        for change in reversed(applied):
            if current_bytes(change.path) == change.after:
                replace_bytes(change.path, change.before)
        for directory in reversed(created_dirs):
            if not any(directory.iterdir()):
                directory.rmdir()
        raise
    finally:
        lock.rmdir()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", type=Path, help="Project directory containing wiki/")
    parser.add_argument("--apply", action="store_true", help="Apply the migration after checking it")
    parser.add_argument("--policy-reviewed", action="store_true", help="Confirm that custom wiki.md rules support 0.3")
    args = parser.parse_args()
    project = args.project_root.expanduser().resolve()
    bundle = project / "wiki"
    index = bundle / "index.md"

    try:
        if bundle.is_symlink() or index.is_symlink() or not index.is_file():
            raise ValueError("Expected a regular wiki/index.md under the project")
        index_contents = index.read_bytes()
        root_index = Document.parse(index_contents.decode("utf-8"))
        version = root_index.version()
        if version == "0.3":
            print("Wiki already declares OKF 0.3.")
            return 0
        if version != "0.2":
            raise ValueError(f"Expected a declared OKF 0.2 wiki, found {version or 'no version'}")
        changes, problems, notes = plan_format_policy(project, args.policy_reviewed)
        data, errors, paths = plan_format(bundle, root_index)
        changes.extend(data)
        problems.extend(errors)
        notes.extend(paths)
        for note in notes:
            print(note)
        if problems:
            for problem in problems:
                print(f"ERROR: {problem}")
            return 1
        for change in changes:
            print(change.path.relative_to(project))
        if args.apply:
            apply_changes(bundle, changes)
            print(f"Migrated {len(changes)} file(s) to OKF 0.3.")
        else:
            print(f"Preview: {len(changes)} file(s) to update. Use --apply to migrate.")
    except (OSError, ValueError) as error:
        raise SystemExit(f"Migration failed: {error}") from error
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

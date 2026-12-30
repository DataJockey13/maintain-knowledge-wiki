#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ruamel.yaml>=0.18.16,<0.19"]
# ///
"""Upgrade to OKF 0.3 first, then set up skill 0.7. The agent handles knowledge recovery."""

from __future__ import annotations

import argparse
import hashlib
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from init_wiki import MARKDOWN_EXAMPLE_RE, project_agent_configs
from migrate_wiki import (
    LEGACY_KNOWLEDGE_HASH, LEGACY_POLICY_HASH, SKILL, WIKI_06, Change, add_log_entry,
    apply_changes, current_bytes, merge_workflow, plan_format,
)
from okf import Document
from source_manifest import load_manifest, processor_version, render_manifest, utc_now


TEMPLATE = SKILL / "assets" / "boilerplate"
AGENTS_05_06 = "b3f4a4c72ff7d61f1818b3ebe743d7cf3da09ed1ae51af9e74e8087f2d423e47"
KNOWLEDGE = "knowledge/index.md"
LINK = "[Projektwissen](../sources/knowledge/index.md)"
INDEX_LINK = re.compile(r"(?<!!)\[[^\]]+\]\(<?(?:\./)?\.\./sources/knowledge/index\.md(?:#[^)>\s]*)?>?\)")


@dataclass
class PolicyUpdate(Change):
    format_change: bool
    knowledge_change: bool


def plan_policies(
    project: Path, version: str, *, keep_okf: bool = False,
) -> tuple[list[PolicyUpdate], list[str]]:
    """Distinguish known older templates from project-owned policies."""
    changes, custom = [], []
    paths = [project / "wiki.md", *project_agent_configs(project)]
    for path in paths:
        name = path.relative_to(project).as_posix()
        before = current_bytes(path)
        if before is None:
            raise ValueError(f"{name} missing. Review the project's wiki policy before migration.")
        text = before.decode("utf-8").replace("\r\n", "\n")
        digest = hashlib.sha256(text.encode()).hexdigest()
        format_change = False
        knowledge_change = True
        if name == "wiki.md":
            template = (TEMPLATE / name).read_text(encoding="utf-8")
            target = version if keep_okf else "0.3"
            if text == template and target == "0.3":
                continue
            if version == "0.2" and digest in {LEGACY_POLICY_HASH, LEGACY_KNOWLEDGE_HASH}:
                format_change = target == "0.3"
                knowledge_change = digest == LEGACY_POLICY_HASH
                if not format_change and not knowledge_change:
                    continue
                replacement = template if format_change else merge_workflow(text, template)
            elif target == "0.3" and digest == WIKI_06:
                replacement = template
            else:
                replacement = None
        elif name == "AGENTS.md":
            template = (TEMPLATE / name).read_text(encoding="utf-8")
            if text == template:
                continue
            replacement = template if digest == AGENTS_05_06 else None
        else:
            replacement = None

        if replacement is None:
            custom.append(name)
            continue
        if b"\r\n" in before:
            replacement = replacement.replace("\n", "\r\n")
        changes.append(PolicyUpdate(path, before, replacement.encode(), format_change, knowledge_change))
    return changes, custom


def with_manifest(
    changes: list[Change], path: Path, before: bytes | None, manifest: dict, seed: Change | None,
) -> Iterator[Change]:
    """Record only a newly installed, linked template after writing it."""
    yield from changes
    if seed is None:
        return
    if current_bytes(seed.path) != seed.after:
        raise OSError("Knowledge index changed during migration")
    digest = hashlib.sha256(seed.after).hexdigest()
    manifest["files"][KNOWLEDGE] = {
        "sha256": digest, "size": len(seed.after),
        "mtime_ns": str(seed.path.stat().st_mtime_ns),
        "status": "processed", "processed_sha256": digest,
        "processed_at": utc_now(), "processor_version": processor_version(None),
    }
    yield Change(path, before, render_manifest(manifest).encode())


def read_index(project: Path) -> tuple[Document, str]:
    bundle = project / "wiki"
    sources = project / "sources"
    for folder in (bundle, sources, sources / "knowledge", project / ".claude"):
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise ValueError(f"Expected a regular directory: {folder}")
    index = bundle / "index.md"
    original = current_bytes(index)
    if original is None:
        raise ValueError("Expected an existing wiki/index.md")
    doc = Document.parse(original.decode("utf-8"))
    version = doc.version()
    if version not in {"0.2", "0.3"}:
        raise ValueError("Expected a declared OKF 0.2 or 0.3 wiki")
    return doc, version


def missing_knowledge_index(project: Path, manifest: dict | None = None) -> bool:
    """A missing file in an existing collection requires review, not a new index."""
    knowledge = project / "sources" / KNOWLEDGE
    if knowledge.is_symlink() or (knowledge.exists() and not knowledge.is_file()):
        raise ValueError(f"Expected a regular file: {knowledge}")
    if knowledge.is_file():
        return False
    if manifest is None:
        path = project / "wiki/.source-manifest.json"
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"Expected a regular file: {path}")
        manifest = load_manifest(path, allow_missing=True)
    if KNOWLEDGE in manifest["files"]:
        raise ValueError("Previously tracked knowledge/index.md is absent. Review before restoring.")
    if knowledge.parent.exists() and any(
        item.name not in {".gitkeep", ".DS_Store"} for item in knowledge.parent.iterdir()
    ):
        raise ValueError("Existing sources/knowledge/ has no index. Review its contents and index them first.")
    return True


def migrate(args: argparse.Namespace) -> int:
    project = args.project_root.expanduser().resolve()
    bundle = project / "wiki"
    index = bundle / "index.md"
    doc, version = read_index(project)
    original = doc.text.encode("utf-8")
    format_changes = []
    if version == "0.2" and not args.keep_okf:
        print("OKF 0.2 → 0.3")
        format_changes, problems, notes = plan_format(bundle, doc)
        for note in notes:
            print(note)
        if problems:
            for problem in problems:
                print(f"ERROR: {problem}")
            return 1
        for change in format_changes:
            print(f"Update {change.path.relative_to(project)}")
    else:
        print(f"OKF {version} stays unchanged")

    print("Conversation knowledge 0.7")
    policies, custom = plan_policies(project, version, keep_okf=args.keep_okf)
    updates = {
        "wiki.md": ("--update-wiki-md", args.update_wiki_md),
        "AGENTS.md": ("--update-agents-md", args.update_agents_md),
    }
    required = []
    for change in policies:
        flag, allowed = updates[change.path.name]
        if not allowed:
            required.append(flag)
        scopes = []
        if change.format_change:
            scopes.append("OKF 0.3")
        if change.knowledge_change:
            scopes.append("automatic conversation knowledge, ideas and open questions")
        print(f"Update stock {change.path.name} for {' and '.join(scopes)}.")
    for name in custom:
        target = version if args.keep_okf else "0.3"
        print(f"Keep {name} unchanged. Check OKF {target} and automatic sources/knowledge/ updates.")
        if name not in args.reviewed:
            required.append(f"--reviewed {name}")

    # Both phases touch the root index and log. Stage the second phase on
    # the exact bytes produced by the first, under one lock and rollback.
    staged = {change.path: change.after for change in format_changes}
    original = staged.get(index, original)
    changes = []
    manifest_path = bundle / ".source-manifest.json"
    manifest_before = current_bytes(manifest_path)
    manifest = load_manifest(manifest_path, allow_missing=True)
    seed = None
    if missing_knowledge_index(project, manifest):
        knowledge = project / "sources" / KNOWLEDGE
        seed = Change(knowledge, None, (TEMPLATE / "sources" / KNOWLEDGE).read_bytes())
        changes.append(seed)

    active = MARKDOWN_EXAMPLE_RE.sub("", doc.body.replace("\r\n", "\n"))
    if not INDEX_LINK.search(active):
        newline = b"\r\n" if b"\r\n" in original else b"\n"
        separator = newline if original.endswith(newline) else newline * 2
        addition = f"* {LINK} – Fachliche Details, Ideen und offene Fragen."
        changes.append(Change(index, original, original + separator + addition.encode() + newline))

    if changes or any(change.knowledge_change for change in policies):
        log = bundle / "log.md"
        before = staged[log] if log in staged else current_bytes(log)
        text = before.decode("utf-8") if before is not None else "# Wiki Update Log\n"
        if Document.parse(text).mapping is not None:
            raise ValueError("Unexpected frontmatter in wiki/log.md")
        after = add_log_entry(
            text, (SKILL / "VERSION").read_text().strip(),
            f"Gesprächswissen unter {LINK} eingerichtet",
        ).encode()
        if before != after:
            changes.append(Change(log, before, after))
    for change in changes:
        name = change.path.relative_to(project)
        print(f"{'Create' if change.before is None else 'Update'} {name}")
    if seed:
        print("Register only the new knowledge/index.md in wiki/.source-manifest.json")
    print("Structure only. This script does not read chats or recover content.")
    print("By default the agent also reconciles available active and archived project chats "
          "with wiki pages, decisions and existing knowledge, even if setup is already complete.")
    if required:
        print("Requires explicit authorization or review: " + " ".join(required))
        if args.apply:
            return 1
    plan = [*format_changes, *policies, *changes]
    if not plan:
        print("No structural changes needed.")
    elif args.apply:
        apply_changes(bundle, with_manifest(plan, manifest_path, manifest_before, manifest, seed))
        print(f"Applied OKF {version if args.keep_okf else '0.3'} and skill 0.7 setup.")
    else:
        print("Preview only. Use --apply to apply the plan.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", type=Path)
    parser.add_argument("--apply", action="store_true", help="Apply changes after all checks")
    parser.add_argument("--keep-okf", action="store_true", help="Explicitly retain the existing OKF version")
    parser.add_argument("--update-wiki-md", action="store_true", help="Authorize updating stock wiki.md")
    parser.add_argument("--update-agents-md", action="store_true", help="Authorize updating stock AGENTS.md")
    parser.add_argument("--reviewed", action="append", default=[], metavar="FILE",
                        help="Confirm a custom policy supports the target OKF version and sources/knowledge/")
    try:
        return migrate(parser.parse_args())
    except (OSError, ValueError) as error:
        raise SystemExit(f"Migration failed: {error}") from error


if __name__ == "__main__":
    raise SystemExit(main())

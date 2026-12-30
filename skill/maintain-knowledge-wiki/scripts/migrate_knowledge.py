#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["ruamel.yaml>=0.18.16,<0.19"]
# ///
"""Set up the 0.7 structure without changing OKF. The agent handles knowledge recovery."""

from __future__ import annotations

import argparse
import hashlib
import re
from collections.abc import Iterator
from pathlib import Path

from init_wiki import MARKDOWN_EXAMPLE_RE, project_agent_configs
from migrate_wiki import (
    LEGACY_KNOWLEDGE_HASH, LEGACY_POLICY_HASH, SKILL, Change, add_log_entry,
    apply_changes, current_bytes,
)
from okf import Document
from source_manifest import load_manifest, processor_version, render_manifest, utc_now


TEMPLATE = SKILL / "assets" / "boilerplate"
WIKI_06 = "b15b028d4470e95a45a298f6270dd98cfde36f4be567366029f558bfc067cc80"
AGENTS_05_06 = "b3f4a4c72ff7d61f1818b3ebe743d7cf3da09ed1ae51af9e74e8087f2d423e47"
KNOWLEDGE = "knowledge/index.md"
LINK = "[Projektwissen](../sources/knowledge/index.md)"
INDEX_LINK = re.compile(r"(?<!!)\[[^\]]+\]\(<?(?:\./)?\.\./sources/knowledge/index\.md(?:#[^)>\s]*)?>?\)")


def legacy_policy(text: str, template: str) -> str:
    """Replace workflow sections only in the known unmodified 0.5 policy."""
    for start, stop in (
        ("# Anweisungen", "## 3. Format:"),
        ("### 4.3 Interne", "## 5. Erzeugung"),
        ("## 8. Arbeitsabläufe", "## 9. Umgang"),
        ("Nach jeder schreibenden Wiki-Aufgabe", "## 12. Entscheidungsprinzipien"),
    ):
        section = template[template.index(start):template.index(stop)]
        text = text[:text.index(start)] + section + text[text.index(stop):]
    return text


def plan_policies(project: Path, version: str) -> tuple[list[Change], list[str]]:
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
        if name == "wiki.md":
            template = (TEMPLATE / name).read_text(encoding="utf-8")
            if text == template and version == "0.3":
                continue
            if version == "0.2" and digest == LEGACY_KNOWLEDGE_HASH:
                continue
            if version == "0.3" and digest == WIKI_06:
                replacement = template
            elif version == "0.2" and digest == LEGACY_POLICY_HASH:
                replacement = legacy_policy(text, template)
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
        changes.append(Change(path, before, replacement.encode()))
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
    print(f"Conversation knowledge 0.7 · OKF {version} stays unchanged")
    changes, custom = plan_policies(project, version)
    updates = {
        "wiki.md": ("--update-wiki-md", args.update_wiki_md),
        "AGENTS.md": ("--update-agents-md", args.update_agents_md),
    }
    required = []
    for change in changes:
        flag, allowed = updates[change.path.name]
        if not allowed:
            required.append(flag)
    for name in custom:
        print(f"Keep {name} unchanged. Check local rules for automatic sources/knowledge/ updates.")
        if name not in args.reviewed:
            required.append(f"--reviewed {name}")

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

    if changes:
        log = bundle / "log.md"
        before = current_bytes(log)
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
        if name.parts[0] in {"wiki.md", "AGENTS.md"}:
            print(f"Update stock {name} for automatic conversation knowledge, ideas and open questions.")
        else:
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
    if not changes:
        print("No structural changes needed.")
    elif args.apply:
        apply_changes(bundle, with_manifest(changes, manifest_path, manifest_before, manifest, seed))
        print("Applied conversation knowledge setup for skill 0.7.")
    else:
        print("Preview only. Use --apply to apply the plan.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", type=Path)
    parser.add_argument("--apply", action="store_true", help="Apply changes after all checks")
    parser.add_argument("--update-wiki-md", action="store_true", help="Authorize updating stock wiki.md")
    parser.add_argument("--update-agents-md", action="store_true", help="Authorize updating stock AGENTS.md")
    parser.add_argument("--reviewed", action="append", default=[], metavar="FILE",
                        help="Confirm a custom policy supports sources/knowledge/ without replacing it")
    try:
        return migrate(parser.parse_args())
    except (OSError, ValueError) as error:
        raise SystemExit(f"Migration failed: {error}") from error


if __name__ == "__main__":
    raise SystemExit(main())

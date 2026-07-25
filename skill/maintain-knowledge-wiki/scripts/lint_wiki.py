#!/usr/bin/env python3
"""Perform dependency-free structural checks on an OKF Markdown bundle."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

RESERVED = {"index.md", "log.md"}
LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
TYPE_RE = re.compile(r"^type:\s*(.+?)\s*$", re.MULTILINE)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lint an OKF v0.2 wiki bundle.")
    parser.add_argument("bundle", nargs="?", type=Path, default=Path("wiki"))
    return parser.parse_args()


def frontmatter(text: str) -> tuple[str | None, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return "\n".join(lines[1:index]), "\n".join(lines[index + 1 :])
    return None, text


def local_link_target(bundle: Path, source: Path, raw_target: str) -> Path | None:
    target = raw_target.strip().split(maxsplit=1)[0].strip("<>")
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc or target.startswith("#"):
        return None
    path_text = unquote(parsed.path)
    if not path_text or not path_text.lower().endswith(".md"):
        return None
    if path_text.startswith("/"):
        return bundle / path_text.lstrip("/")
    return source.parent / path_text


def main() -> int:
    bundle = parse_args().bundle.expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not bundle.is_dir():
        print(f"ERROR: Bundle directory does not exist: {bundle}")
        return 2

    markdown_files = sorted(bundle.rglob("*.md"))
    if not (bundle / "index.md").exists():
        warnings.append("Root index.md is missing")
    if not (bundle / "log.md").exists():
        warnings.append("Root log.md is missing")

    for path in markdown_files:
        relative = path.relative_to(bundle)
        text = path.read_text(encoding="utf-8")

        if path.name not in RESERVED:
            metadata, _ = frontmatter(text)
            if metadata is None:
                errors.append(f"{relative}: missing or unclosed YAML frontmatter")
            else:
                match = TYPE_RE.search(metadata)
                if not match or not match.group(1).strip().strip("'\""):
                    errors.append(f"{relative}: missing or empty type")

        if path.name == "index.md" and path != bundle / "index.md":
            metadata, _ = frontmatter(text)
            if metadata is not None:
                errors.append(f"{relative}: only the root index may have frontmatter")

        if path.name == "log.md":
            for heading in re.findall(r"^## (.+?)\s*$", text, re.MULTILINE):
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", heading):
                    errors.append(f"{relative}: invalid log date heading '{heading}'")

        for raw_target in LINK_RE.findall(text):
            target = local_link_target(bundle, path, raw_target)
            if target is not None and not target.resolve().exists():
                warnings.append(f"{relative}: broken link -> {raw_target}")

    for message in errors:
        print(f"ERROR: {message}")
    for message in warnings:
        print(f"WARN: {message}")

    print(
        f"Checked {len(markdown_files)} Markdown files: "
        f"{len(errors)} error(s), {len(warnings)} warning(s)."
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

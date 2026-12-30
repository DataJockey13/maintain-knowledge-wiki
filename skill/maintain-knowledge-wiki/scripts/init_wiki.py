#!/usr/bin/env python3
"""Initialize a project from the skill's knowledge-wiki boilerplate."""

from __future__ import annotations

import argparse
import filecmp
import os
import re
import shutil
from datetime import date
from pathlib import Path

INITIALIZED_LOG_RE = re.compile(
    r"# Wiki Update Log\n\n"
    r"## \d{4}-\d{2}-\d{2}\n\n"
    r"\* \*\*Initialization\*\*: Wissensdatenbank nach OKF v0\.[23] initialisiert\.\n?"
)
MANIFEST_RELATIVE_PATH = Path("wiki/.source-manifest.json")
REQUIRED_DIRECTORIES = (
    Path("sources"), Path("sources/decisions"), Path("sources/knowledge")
)
AGENT_CONFIG_RELATIVE_PATH = Path("AGENTS.md")
PROJECT_AGENT_CONFIG_NAMES = frozenset({"agents.md", "claude.md"})
WIKI_REFERENCE_RE = re.compile(
    r"(?<![\w/.-])(?:\.{1,2}/)?wiki(?:\.md|/index\.md)(?![\w/.-])"
)
AGENTS_IMPORT_RE = re.compile(r"(?<!\S)@(?:\.{1,2}/)?AGENTS\.md(?=\s|$)", re.IGNORECASE)
MARKDOWN_EXAMPLE_RE = re.compile(
    r"<!--.*?-->|^[ \t]{0,3}(?P<fence>`{3,}|~{3,})[^\n]*\n.*?"
    r"^[ \t]{0,3}(?P=fence)[`~]*[ \t]*$",
    re.MULTILINE | re.DOTALL,
)
PROTECTED_AGENT_CONFIG_FILENAMES = frozenset(
    {"agents.md", "claude.md", "soul.md", ".cursorrules", ".clinerules"}
)
PROTECTED_AGENT_CONFIG_DIRECTORIES = frozenset({".claude", ".codex", ".hermes"})


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Copy the agent-managed wiki boilerplate into a project."
    )
    parser.add_argument("project_root", type=Path, help="Target project directory")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite differing wiki boilerplate files in the target project",
    )
    agent_config = parser.add_mutually_exclusive_group()
    agent_config.add_argument(
        "--skip-agent-config",
        action="store_true",
        help="Skip creating or updating project agent instructions",
    )
    agent_config.add_argument(
        "--include-agent-config",
        dest="skip_agent_config",
        action="store_false",
        help=argparse.SUPPRESS,
    )
    return parser.parse_args()


def is_protected_agent_config(relative: Path) -> bool:
    return (
        relative.name.casefold() in PROTECTED_AGENT_CONFIG_FILENAMES
        or any(
            part.casefold() in PROTECTED_AGENT_CONFIG_DIRECTORIES
            for part in relative.parts[:-1]
        )
    )


def template_files(template_root: Path) -> list[tuple[Path, Path]]:
    files = sorted(
        (path, path.relative_to(template_root))
        for path in template_root.rglob("*")
        if path.is_file()
        and not is_protected_agent_config(path.relative_to(template_root))
    )
    if not any(relative == MANIFEST_RELATIVE_PATH for _, relative in files):
        fallback = template_root.parent / "source-manifest.json"
        if not fallback.is_file():
            raise SystemExit(f"Source manifest template not found: {fallback}")
        files.append((fallback, MANIFEST_RELATIVE_PATH))
    return sorted(files, key=lambda item: item[1])


def project_agent_configs(project_root: Path) -> list[Path]:
    configs = sorted(
        path for path in project_root.iterdir()
        if path.name.casefold() in PROJECT_AGENT_CONFIG_NAMES
    )
    claude_dir = project_root / ".claude"
    if claude_dir.is_dir() and not claude_dir.is_symlink():
        configs.extend(sorted(
            path for path in claude_dir.iterdir() if path.name.casefold() == "claude.md"
        ))
    return configs


def add_wiki_reference(path: Path, project_root: Path, linked_configs: set[Path]) -> str:
    label = path.relative_to(project_root).as_posix()
    if path.is_symlink() or not path.is_file():
        return f"- {label} ausgelassen (keine reguläre Projektdatei)."

    def open_existing(filename: str, flags: int) -> int:
        return os.open(filename, flags | getattr(os, "O_NOFOLLOW", 0))

    with open(path, "r+b", opener=open_existing) as config:
        # Closing the file releases the lock, including on an early return.
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(config.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(config, fcntl.LOCK_EX)

        contents = config.read()
        try:
            text = contents.decode("utf-8")
        except UnicodeDecodeError:
            return f"- {label} ausgelassen (Datei ist nicht als UTF-8 kodiert)."

        active_text = MARKDOWN_EXAMPLE_RE.sub("", text.replace("\r\n", "\n"))
        if WIKI_REFERENCE_RE.search(active_text):
            linked_configs.add(path)
            return f"- {label} verweist bereits auf das Projektwiki."

        if path.name.casefold() == "claude.md":
            for match in AGENTS_IMPORT_RE.finditer(active_text):
                imported = Path(os.path.abspath(path.parent / match[0][1:]))
                if imported in linked_configs:
                    return f"- {label} bindet den Wiki-Hinweis über AGENTS.md ein."

        wiki_path = Path(os.path.relpath(project_root, path.parent)).as_posix()
        newline = "\r\n" if b"\r\n" in contents else "\n"
        separator = ""
        if contents and not contents.endswith((newline * 2).encode()):
            separator = newline if contents.endswith(newline.encode()) else newline * 2
        note = newline.join((
            "## Projektwiki",
            "",
            "Nutze bei projektbezogenen Fragen und Änderungen das Projektwiki.",
            f"Lies dazu [{wiki_path}/wiki.md]({wiki_path}/wiki.md) und beginne beim "
            f"[Wiki-Index]({wiki_path}/wiki/index.md).",
            "",
        ))
        config.write((separator + note).encode("utf-8"))
        linked_configs.add(path)
        return f"- Wiki-Hinweis in {label} ergänzt."


def configure_wiki_access(project_root: Path, contents: bytes) -> tuple[bool, list[str]]:
    configs = project_agent_configs(project_root)
    if not configs:
        try:
            with (project_root / AGENT_CONFIG_RELATIVE_PATH).open("xb") as config:
                config.write(contents)
        except FileExistsError:
            configs = project_agent_configs(project_root)
        else:
            return True, ["- AGENTS.md aus der Boilerplate installiert."]

    # Process AGENTS.md first so an existing Claude import can reuse its reference.
    configs.sort(key=lambda path: path.name.casefold())
    linked_configs: set[Path] = set()
    messages = []
    for path in configs:
        try:
            messages.append(add_wiki_reference(path, project_root, linked_configs))
        except OSError as error:
            label = path.relative_to(project_root).as_posix()
            messages.append(
                f"- Wiki-Hinweis in {label} konnte nicht geprüft oder ergänzt werden "
                f"({error.strerror})."
            )
    return False, messages


def matches_template_or_initialized_log(
    source: Path, target: Path, relative: Path
) -> bool:
    if filecmp.cmp(source, target, shallow=False):
        return True
    return (
        relative == Path("wiki/log.md")
        and INITIALIZED_LOG_RE.fullmatch(target.read_text(encoding="utf-8")) is not None
    )


def main() -> int:
    args = parse_args()
    project_root = args.project_root.expanduser().resolve()
    template_root = Path(__file__).resolve().parent.parent / "assets" / "boilerplate"

    if not template_root.is_dir():
        raise SystemExit(f"Boilerplate not found: {template_root}")

    files = template_files(template_root)
    conflicts = []
    for source, relative in files:
        target = project_root / relative
        if relative.parts[0] == "sources" and (
            target.is_symlink() or any((project_root / p).is_symlink() for p in relative.parents)
        ):
            raise SystemExit(f"Refusing to initialize sources through a symlink: {relative}")
        if target.exists() and not matches_template_or_initialized_log(
            source, target, relative
        ):
            conflicts.append(relative)

    # Even --force is for boilerplate, never for a project's accumulated knowledge.
    if args.force:
        conflicts = [path for path in conflicts if path.parts[0] == "sources"]
    if conflicts:
        rendered = "\n".join(f"  - {path}" for path in conflicts)
        hint = (
            "Existing project sources are protected even with --force."
            if any(path.parts[0] == "sources" for path in conflicts)
            else "Run again with --force only when replacement is intended."
        )
        raise SystemExit(
            "Refusing to overwrite differing files:\n"
            f"{rendered}\n{hint}"
        )

    agent_config_contents = None
    if not args.skip_agent_config:
        agent_config_contents = (template_root / AGENT_CONFIG_RELATIVE_PATH).read_bytes()

    created = 0
    unchanged = 0
    overwritten = 0
    for source, relative in files:
        target = project_root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and matches_template_or_initialized_log(
            source, target, relative
        ):
            unchanged += 1
            continue
        existed = target.exists()
        shutil.copy2(source, target)
        overwritten += int(existed)
        created += int(not existed)

    for relative in REQUIRED_DIRECTORIES:
        (project_root / relative).mkdir(parents=True, exist_ok=True)

    log_path = project_root / "wiki" / "log.md"
    if log_path.exists() and log_path.read_text(encoding="utf-8").strip() == "# Wiki Update Log":
        log_path.write_text(
            "# Wiki Update Log\n\n"
            f"## {date.today().isoformat()}\n\n"
            "* **Initialization**: Wissensdatenbank nach OKF v0.3 initialisiert.\n",
            encoding="utf-8",
        )

    if agent_config_contents is None:
        agent_config_status = ["- Projektanweisungen wurden auf Wunsch ausgelassen."]
    else:
        config_created, agent_config_status = configure_wiki_access(
            project_root, agent_config_contents
        )
        created += int(config_created)

    print(
        f"Initialized {project_root}: "
        f"{created} created, {overwritten} overwritten, {unchanged} unchanged."
    )
    print(
        "\nKurzanleitung:\n"
        "- Lege Originalquellen unter `sources/` ab und bitte den Agenten, sie einzulesen.\n"
        "- Der Agent integriert Gesprächswissen, Ideen und offene Fragen automatisch "
        "unter `sources/knowledge/` und hält Beschlüsse unter `sources/decisions/` fest.\n"
        "- Nutze `wiki/index.md` für den Überblick und `sources/knowledge/index.md` für Details."
    )
    for status in agent_config_status:
        print(status)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

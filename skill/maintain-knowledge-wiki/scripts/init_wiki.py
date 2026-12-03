#!/usr/bin/env python3
"""Initialize a project from the skill's knowledge-wiki boilerplate."""

from __future__ import annotations

import argparse
import filecmp
import re
import shutil
from datetime import date
from pathlib import Path

INITIALIZED_LOG_RE = re.compile(
    r"# Wiki Update Log\n\n"
    r"## \d{4}-\d{2}-\d{2}\n\n"
    r"\* \*\*Initialization\*\*: Wissensdatenbank nach OKF v0\.2 initialisiert\.\n?"
)
MANIFEST_RELATIVE_PATH = Path("wiki/.source-manifest.json")
REQUIRED_DIRECTORIES = (Path("sources"), Path("sources/decisions"))
AGENT_CONFIG_RELATIVE_PATH = Path("AGENTS.md")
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
        help="Skip installation of the bundled AGENTS.md",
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


def install_agent_config(project_root: Path, contents: bytes) -> bool:
    target = project_root / AGENT_CONFIG_RELATIVE_PATH
    if any(
        entry.name.casefold() == target.name.casefold() for entry in project_root.iterdir()
    ):
        return False
    try:
        with target.open("xb") as config:
            config.write(contents)
    except FileExistsError:
        return False
    return True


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
        if target.exists() and not matches_template_or_initialized_log(
            source, target, relative
        ):
            conflicts.append(relative)

    if conflicts and not args.force:
        rendered = "\n".join(f"  - {path}" for path in conflicts)
        raise SystemExit(
            "Refusing to overwrite differing files:\n"
            f"{rendered}\nRun again with --force only when replacement is intended."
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
            "* **Initialization**: Wissensdatenbank nach OKF v0.2 initialisiert.\n",
            encoding="utf-8",
        )

    if agent_config_contents is None:
        agent_config_status = "- AGENTS.md wurde auf Wunsch ausgelassen."
    elif install_agent_config(project_root, agent_config_contents):
        created += 1
        agent_config_status = "- AGENTS.md aus der Boilerplate installiert."
    else:
        unchanged += 1
        agent_config_status = "- Vorhandene AGENTS.md beibehalten."

    print(
        f"Initialized {project_root}: "
        f"{created} created, {overwritten} overwritten, {unchanged} unchanged."
    )
    print(
        "\nKurzanleitung:\n"
        "- Originalquellen unter `sources/` ablegen; Entscheidungen verwaltet "
        "der Agent unter `sources/decisions/`.\n"
        "- Codex bitten, Quellen zu integrieren, das Wiki zu befragen oder "
        "Entscheidungen festzuhalten.\n"
        "- Der Skill pflegt `wiki/`, Provenienz, Index, Log und Quellenstatus."
    )
    print(agent_config_status)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

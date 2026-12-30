"""Read OKF frontmatter and resolve bundle paths for linting and migration."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

try:
    from ruamel.yaml import YAML, YAMLError
    from ruamel.yaml.nodes import MappingNode, ScalarNode, SequenceNode
except ImportError as error:
    raise SystemExit(
        "YAML support is required. Install ruamel.yaml>=0.18.16,<0.19 "
        "or use uv run --script."
    ) from error


RESERVED = {"index.md", "log.md"}
STRING_TAG = "tag:yaml.org,2002:str"
FRONTMATTER_DELIMITER = re.compile(r"^---(?:\r?\n|\r|$)", re.MULTILINE)


def field(mapping: MappingNode, name: str) -> ScalarNode | MappingNode | SequenceNode | None:
    for key, value in mapping.value:
        if isinstance(key, ScalarNode) and key.tag == STRING_TAG and key.value == name:
            return value
    return None


@dataclass
class Document:
    text: str
    mapping: MappingNode | None
    offset: int = 0
    body_start: int = 0

    @classmethod
    def parse(cls, text: str) -> Document:
        opening = FRONTMATTER_DELIMITER.match(text)
        if opening is None:
            return cls(text, None)
        closing = FRONTMATTER_DELIMITER.search(text, opening.end())
        if closing is None:
            raise ValueError("unclosed YAML frontmatter")
        frontmatter = text[opening.end():closing.start()]
        try:
            yaml = YAML(typ="safe", pure=True)
            yaml.load(frontmatter)  # Check mapping syntax, duplicate keys and tags.
            mapping = yaml.compose(frontmatter)
        except (YAMLError, ValueError, TypeError) as error:
            raise ValueError(f"invalid YAML frontmatter: {error}") from error
        if not isinstance(mapping, MappingNode):
            raise ValueError("YAML frontmatter must be a mapping")
        return cls(text, mapping, opening.end(), closing.end())

    @property
    def body(self) -> str:
        return self.text[self.body_start:]

    def version(self) -> str | None:
        version = field(self.mapping, "okf_version") if self.mapping else None
        if version is None:
            return None
        if not isinstance(version, ScalarNode) or not re.fullmatch(r"\d+\.\d+", version.value):
            raise ValueError("okf_version must have the form major.minor")
        return version.value

    def is_concept(self) -> bool:
        value = field(self.mapping, "type") if self.mapping else None
        return isinstance(value, ScalarNode) and value.tag == STRING_TAG and bool(value.value.strip())

    def scalar_edit(self, node: ScalarNode, value: str) -> tuple[int, int, str]:
        if node.anchor or node.style in {"|", ">"}:
            raise ValueError("update this anchored or multi-line YAML scalar manually")
        start = self.offset + node.start_mark.index
        end = self.offset + node.end_mark.index
        # A JSON string is also a YAML double-quoted scalar. Surrounding text is untouched.
        return start, end, json.dumps(value, ensure_ascii=False)


@dataclass
class PathField:
    name: str
    node: ScalarNode
    anchored: bool

    @property
    def allows_scope(self) -> bool:
        return self.name.startswith("sources[")


def path_fields(mapping: MappingNode):
    for name in ("resource", "computation", "superseded_by"):
        value = field(mapping, name)
        if isinstance(value, ScalarNode) and value.tag == STRING_TAG:
            yield PathField(name, value, bool(mapping.anchor))

    for name in ("executor", "attester"):
        group = field(mapping, name)
        if isinstance(group, MappingNode):
            value = field(group, "resource")
            if isinstance(value, ScalarNode) and value.tag == STRING_TAG:
                yield PathField(f"{name}.resource", value, bool(mapping.anchor or group.anchor))

    sources = field(mapping, "sources")
    if isinstance(sources, (MappingNode, SequenceNode)):
        entries = sources.value if isinstance(sources, SequenceNode) else [sources]
        for index, entry in enumerate(entries):
            if isinstance(entry, MappingNode):
                value = field(entry, "resource")
                if isinstance(value, ScalarNode) and value.tag == STRING_TAG:
                    yield PathField(
                        f"sources[{index}].resource", value,
                        bool(mapping.anchor or sources.anchor or entry.anchor),
                    )


def visible_target(bundle: Path, candidate: Path) -> Path | None:
    """Return a visible path inside the bundle without trusting symlink targets."""
    path = Path(os.path.normpath(candidate))
    if not path.is_relative_to(bundle):
        return None
    relative = path.relative_to(bundle)
    if any(part.startswith(".") for part in relative.parts):
        return None
    try:
        real = path.resolve()
    except (OSError, RuntimeError):
        return None
    if not real.is_relative_to(bundle) or any(
        part.startswith(".") for part in real.relative_to(bundle).parts
    ):
        return None
    return path


def markdown_files(bundle: Path):
    for directory, subdirectories, filenames in os.walk(bundle):
        subdirectories[:] = sorted(name for name in subdirectories if not name.startswith("."))
        for name in sorted(filenames):
            path = Path(directory) / name
            if name.endswith(".md") and visible_target(bundle, path) and path.is_file():
                yield path


def exists_with_case(bundle: Path, path: Path) -> bool:
    if not path.exists():
        return False
    current = bundle
    for part in path.relative_to(bundle).parts:
        if part not in os.listdir(current):
            return False
        current /= part
    return True


def classify_path(
    bundle: Path, source: Path, value: str, *, okf_version: str | None = "0.3", allows_scope: bool = False
) -> str:
    if not value:
        return "external"
    if any(character.isspace() for character in value):
        return "external" if allows_scope else "invalid"
    try:
        url = urlsplit(value)
    except ValueError:
        return "invalid"
    if url.scheme or url.netloc or not url.path:
        return "external"
    path = unquote(url.path)
    if "\x00" in path:
        return "invalid"
    raw_target = bundle / path.lstrip("/") if path.startswith("/") else source.parent / path
    # Project sources are external to OKF. Classify relative paths lexically
    # without following a link or testing existence outside the bundle.
    if not path.startswith("/") and not Path(os.path.normpath(raw_target)).is_relative_to(bundle):
        return "external"
    current = visible_target(bundle, raw_target)
    matches_current = current is not None and exists_with_case(bundle, current)
    if (
        okf_version in {None, "0.1", "0.2"}
        and not path.startswith(("/", "./", "../"))
        and source.parent != bundle
    ):
        # A declared 0.2 bundle uses the root convention of the legacy examples.
        # Undeclared and 0.1 bundles use the file-relative interpretation first.
        if okf_version == "0.2" or not matches_current:
            old = visible_target(bundle, bundle / path)
            if old is not None and old != current and exists_with_case(bundle, old):
                return "legacy"
        if current is not None and not matches_current and not (allows_scope and not re.search(r"[/.]", path)):
            return "unresolved-legacy"
    if current is None:
        return "outside"
    if matches_current:
        return "local"
    if allows_scope and not re.search(r"[/.]", path):
        return "external"
    return "missing"

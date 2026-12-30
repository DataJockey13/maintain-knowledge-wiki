import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skill/maintain-knowledge-wiki/scripts"
UPDATE = ("--update-wiki-md", "--update-agents-md")


class KnowledgeMigrationTests(unittest.TestCase):
    def setUp(self):
        project = tempfile.TemporaryDirectory(prefix=".knowledge-migration-", dir=REPO)
        self.addCleanup(project.cleanup)
        self.root = Path(project.name)
        self.wiki = self.root / "wiki"
        self.index = self.wiki / "index.md"
        self.knowledge = self.root / "sources/knowledge"
        self.manifest = self.wiki / ".source-manifest.json"
        shutil.copytree(REPO / "boilerplate", self.root, dirs_exist_ok=True)
        shutil.rmtree(self.knowledge)
        self.index.write_bytes(
            b'---\r\nokf_version: "0.3"\r\nx-project: example\r\n---\r\n\r\n# Existing\r\n'
        )

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() if p.is_file() else None
                for p in self.root.rglob("*")}

    def run_script(self, name, *args, success=True):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / name), *map(str, args)],
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def migrate(self, *args, success=True):
        return self.run_script("migrate_knowledge.py", self.root, *args, success=success)

    def test_preview_apply_repeat_preserve_content_and_pending_sources(self):
        (self.root / "sources/decisions/topic.md").write_bytes(b"# Original decision\n")
        (self.root / "sources/unrelated.txt").write_bytes(b"untouched")
        self.run_script("source_manifest.py", "scan", self.root)
        self.run_script("source_manifest.py", "mark-processed", self.root, "decisions/topic.md")
        entries = json.loads(self.manifest.read_bytes())["files"]
        before = self.snapshot()
        self.assertIn("sources/knowledge/index.md", self.migrate())
        self.assertEqual(before, self.snapshot())
        self.migrate("--apply")
        after = self.snapshot()
        for path, data in before.items():
            if str(path) not in {"wiki/index.md", "wiki/log.md", "wiki/.source-manifest.json"}:
                self.assertEqual(after[path], data)
        self.assertTrue(self.index.read_bytes().startswith(before[Path("wiki/index.md")]))
        self.assertNotIn(b"\n", self.index.read_bytes().replace(b"\r\n", b""))
        self.assertEqual(self.index.read_bytes().count(b"../sources/knowledge/index.md"), 1)
        self.assertEqual((self.wiki / "log.md").read_bytes().count(b"**Migration**"), 1)
        files = json.loads(self.manifest.read_bytes())["files"]
        self.assertEqual(files.pop("knowledge/index.md")["status"], "processed")
        self.assertEqual(files, entries)
        self.migrate("--apply")
        self.assertEqual(after, self.snapshot())
        result = json.loads(self.run_script("source_manifest.py", "scan", self.root, "--full", "--json"))
        self.assertEqual(result["pending"], ["unrelated.txt"])
        self.assertEqual(result["warnings"], [])

    def test_custom_rules_require_review_and_remain_byte_identical(self):
        names = ["AGENTS.md", "wiki.md", "CLAUDE.md", ".claude/CLAUDE.md"]
        for name in names:
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"Custom rules for sources/knowledge/\r\n")
        before = self.snapshot()
        self.migrate("--apply", *UPDATE, success=False)
        self.assertEqual(before, self.snapshot())
        flags = [value for name in names for value in ("--reviewed", name)]
        self.migrate("--apply", *flags)
        for name in names:
            self.assertEqual((self.root / name).read_bytes(), before[Path(name)])

    def test_setup_leaves_chat_exports_for_the_agent(self):
        chats = self.root / "sources/chats"
        chats.mkdir()
        (chats / "active.md").write_bytes(b"Unreviewed project conversation")
        (chats / "archive.md").write_bytes(b"Previously reviewed conversation")
        self.run_script("source_manifest.py", "scan", self.root)
        self.run_script("source_manifest.py", "mark-processed", self.root, "chats/archive.md")
        before = self.snapshot()
        entries = json.loads(self.manifest.read_bytes())["files"]
        for flags in [(), ("--apply",), ("--apply",)]:
            output = self.migrate(*flags)
            files = json.loads(self.manifest.read_bytes())["files"]
            for name in ("chats/active.md", "chats/archive.md"):
                path = Path("sources") / name
                self.assertEqual((self.root / path).read_bytes(), before[path])
                self.assertNotIn(before[path].decode(), output)
                self.assertEqual(files[name], entries[name])
            if flags:
                self.assertEqual(
                    (self.knowledge / "index.md").read_bytes(),
                    (REPO / "boilerplate/sources/knowledge/index.md").read_bytes(),
                )

    def test_existing_index_and_active_link_are_preserved(self):
        self.knowledge.mkdir()
        (self.knowledge / "index.md").write_bytes(b"[Detail](detail.md)\n")
        (self.knowledge / "detail.md").write_bytes(b"Unique details")
        self.index.write_bytes(self.index.read_bytes() + b"[Details](../sources/knowledge/index.md)\r\n")
        before = self.snapshot()
        self.migrate("--apply")
        self.assertEqual(before, self.snapshot())

    def test_partial_knowledge_tree_is_never_replaced(self):
        self.knowledge.mkdir()
        (self.knowledge / "topic.md").write_bytes(b"Unreviewed material")
        before = self.snapshot()
        self.migrate("--apply", success=False)
        self.assertEqual(before, self.snapshot())

    def test_example_link_does_not_replace_navigation(self):
        example = b"[Example](../sources/knowledge/index.md)"
        self.index.write_bytes(self.index.read_bytes() + b"\r\n```md\r\n" + example + b"\r\n```\r\n")
        self.migrate("--apply")
        self.assertEqual(self.index.read_bytes().count(b"../sources/knowledge/index.md"), 2)
        self.assertIn(example, self.index.read_bytes())

    def test_conflicts_abort_before_writing(self):
        other = self.root / "other"
        other.mkdir()
        self.knowledge.symlink_to(other, target_is_directory=True)
        before = self.snapshot()
        self.migrate("--apply", success=False)
        self.assertEqual(before, self.snapshot())
        self.knowledge.unlink()
        (self.wiki / ".okf-migration.lock").mkdir()
        before = self.snapshot()
        self.migrate("--apply", success=False)
        self.assertEqual(before, self.snapshot())

    @unittest.skipUnless(shutil.which("git"), "Historical templates require Git")
    def test_stock_policies_require_explicit_flags_and_preserve_both_formats(self):
        # Exercise the actual released templates when their tags are available.
        for tag, version in (("v0.5.0", "0.2"), ("v0.6.1", "0.3")):
            with self.subTest(tag=tag):
                for name in ("wiki.md", "AGENTS.md", "wiki/index.md"):
                    show = subprocess.run(
                        ["git", "show", f"{tag}:boilerplate/{name}"], cwd=REPO, capture_output=True,
                    )
                    if show.returncode:
                        self.skipTest(f"Historical template {tag} unavailable")
                    (self.root / name).write_bytes(show.stdout)
                self.manifest.write_bytes((REPO / "boilerplate/wiki/.source-manifest.json").read_bytes())
                (self.wiki / "log.md").write_bytes(b"# Wiki Update Log\n")
                if self.knowledge.exists():
                    shutil.rmtree(self.knowledge)
                before = self.snapshot()
                offer = json.loads(self.run_script("check_migration.py", self.root))
                self.assertEqual(offer["status"], "available")
                self.assertCountEqual(offer["legacy_policies"], ["AGENTS.md", "wiki.md"])
                self.assertEqual(offer["okf_version"], version)
                self.migrate("--apply", "--update-wiki-md", success=False)
                self.assertEqual(before, self.snapshot())
                self.migrate("--apply", *UPDATE)
                self.assertIn(f'okf_version: "{version}"', self.index.read_text())
                self.assertIn(f"Open Knowledge Format {version}", (self.root / "wiki.md").read_text())
                for name in ("AGENTS.md", "wiki.md"):
                    self.assertIn("sources/knowledge/", (self.root / name).read_text())
                after = self.snapshot()
                self.assertEqual(json.loads(self.run_script("check_migration.py", self.root))["status"],
                                 "current")
                self.migrate("--apply")
                self.assertEqual(after, self.snapshot())
                self.assertIn("0 warning(s)", self.run_script("lint_wiki.py", self.wiki))
                if version == "0.2":
                    self.run_script("migrate_wiki.py", self.root, "--apply")
                    self.assertIn('okf_version: "0.3"', self.index.read_text())
                    self.assertEqual((self.root / "wiki.md").read_bytes(), (REPO / "boilerplate/wiki.md").read_bytes())

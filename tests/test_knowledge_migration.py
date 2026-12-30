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

    def install_stock(self, tag):
        if not shutil.which("git"):
            self.skipTest("Historical templates require Git")
        for name in ("wiki.md", "AGENTS.md", "wiki/index.md"):
            show = subprocess.run(
                ["git", "show", f"{tag}:boilerplate/{name}"], cwd=REPO, capture_output=True,
            )
            if show.returncode:
                self.skipTest(f"Historical template {tag} unavailable")
            (self.root / name).write_bytes(show.stdout)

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

    def test_stock_policies_require_explicit_flags_and_upgrade_both_formats(self):
        # Exercise the actual released templates when their tags are available.
        for tag, version in (("v0.5.0", "0.2"), ("v0.6.1", "0.3")):
            with self.subTest(tag=tag):
                self.install_stock(tag)
                self.manifest.write_bytes((REPO / "boilerplate/wiki/.source-manifest.json").read_bytes())
                (self.wiki / "log.md").write_bytes(b"# Wiki Update Log\n")
                if self.knowledge.exists():
                    shutil.rmtree(self.knowledge)
                before = self.snapshot()
                offer = json.loads(self.run_script("check_migration.py", self.root))
                self.assertEqual(offer["status"], "available")
                self.assertCountEqual(offer["legacy_policies"], ["AGENTS.md", "wiki.md"])
                self.assertEqual(offer["okf_version"], version)
                steps = ["okf-0.3", "knowledge-0.7"] if version == "0.2" else ["knowledge-0.7"]
                self.assertEqual(offer["steps"], steps)
                self.migrate()
                self.migrate("--apply", "--update-wiki-md", success=False)
                self.migrate("--apply", "--update-agents-md", success=False)
                self.assertEqual(before, self.snapshot())
                self.migrate("--apply", *UPDATE)
                self.assertIn('okf_version: "0.3"', self.index.read_text())
                self.assertEqual((self.wiki / "log.md").read_bytes().count(b"**Migration**"), len(steps))
                for name in ("AGENTS.md", "wiki.md"):
                    self.assertEqual((self.root / name).read_bytes(), (REPO / "boilerplate" / name).read_bytes())
                after = self.snapshot()
                self.assertEqual(json.loads(self.run_script("check_migration.py", self.root))["status"],
                                 "current")
                self.migrate("--apply")
                self.assertEqual(after, self.snapshot())
                self.assertIn("0 warning(s)", self.run_script("lint_wiki.py", self.wiki))

    def test_explicit_keep_okf_leaves_only_format_upgrade(self):
        self.install_stock("v0.5.0")
        self.migrate("--apply", "--keep-okf", *UPDATE)
        self.assertIn('okf_version: "0.2"', self.index.read_text())
        self.assertIn("Open Knowledge Format 0.2", (self.root / "wiki.md").read_text())
        before = self.snapshot()
        offer = json.loads(self.run_script("check_migration.py", self.root))
        self.assertEqual(offer["steps"], ["okf-0.3"])
        self.assertEqual(offer["format_policies"], ["wiki.md"])
        self.assertEqual(offer["legacy_policies"], [])
        self.migrate("--apply", "--keep-okf")
        self.migrate("--apply", success=False)
        self.assertEqual(before, self.snapshot())
        self.migrate("--apply", "--update-wiki-md")
        self.assertIn('okf_version: "0.3"', self.index.read_text())
        self.assertEqual((self.root / "wiki.md").read_bytes(), (REPO / "boilerplate/wiki.md").read_bytes())
        self.assertEqual(self.manifest.read_bytes(), before[Path("wiki/.source-manifest.json")])
        self.assertEqual((self.wiki / "log.md").read_bytes().count(b"**Migration**"), 2)

    def test_format_only_preserves_decisions_only_workflow(self):
        self.install_stock("v0.5.0")
        original = (self.root / "AGENTS.md").read_bytes()
        self.run_script("migrate_wiki.py", self.root, "--apply")
        self.assertIn('okf_version: "0.3"', self.index.read_text())
        self.assertEqual((self.root / "AGENTS.md").read_bytes(), original)
        self.assertFalse(self.knowledge.exists())
        self.assertNotIn("sources/knowledge/", (self.root / "wiki.md").read_text())
        offer = json.loads(self.run_script("check_migration.py", self.root))
        self.assertEqual(offer["steps"], ["knowledge-0.7"])
        self.assertCountEqual(offer["legacy_policies"], ["wiki.md", "AGENTS.md"])
        self.migrate("--apply", *UPDATE)
        self.assertIn("0 warning(s)", self.run_script("lint_wiki.py", self.wiki))

    def test_combined_migration_preserves_custom_policy_and_index(self):
        self.index.write_bytes(self.index.read_bytes().replace(b"0.3", b"0.2"))
        custom = self.root / "wiki.md"
        custom.write_bytes(b"Custom OKF 0.3 and sources/knowledge/ policy\r\n")
        before = self.snapshot()
        self.migrate("--apply", *UPDATE, success=False)
        self.assertEqual(before, self.snapshot())
        self.migrate("--apply", "--reviewed", "wiki.md")
        self.assertEqual(custom.read_bytes(), before[Path("wiki.md")])
        self.assertTrue(self.index.read_bytes().startswith(
            before[Path("wiki/index.md")].replace(b"0.2", b"0.3")))
        self.assertNotIn(b"\n", self.index.read_bytes().replace(b"\r\n", b""))
        self.assertEqual((self.wiki / "log.md").read_bytes().count(b"**Migration**"), 2)

    def test_failed_manifest_write_rolls_back_both_phases(self):
        self.install_stock("v0.5.0")
        before = self.snapshot()
        fault = """
import sys, migrate_knowledge, migrate_wiki
replace = migrate_wiki.replace_bytes
def fail_on_manifest(path, content):
    if path.name == '.source-manifest.json':
        assert b'0.3' in (path.parent / 'index.md').read_bytes()
        assert (path.parent.parent / 'sources/knowledge/index.md').exists()
        raise OSError('simulated manifest failure')
    replace(path, content)
migrate_wiki.replace_bytes = fail_on_manifest
sys.exit(migrate_knowledge.main())
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", fault, self.root, "--apply", *UPDATE],
            cwd=SCRIPTS, capture_output=True, text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("simulated manifest failure", result.stderr)
        self.assertEqual(before, self.snapshot())

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skill/maintain-knowledge-wiki"
SCRIPTS = SKILL / "scripts"


class ConversationKnowledgeTests(unittest.TestCase):
    def setUp(self):
        project = tempfile.TemporaryDirectory(prefix=".knowledge-test-", dir=REPO)
        self.addCleanup(project.cleanup)
        self.root = Path(project.name)
        self.wiki = self.root / "wiki"
        self.sources = self.root / "sources"
        self.knowledge = self.sources / "knowledge"
        self.index = self.knowledge / "index.md"

    def script(self, name, *args, success=True):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / name), *map(str, args)],
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def manifest(self, command, *args):
        output = self.script("source_manifest.py", command, self.root, *args, "--json")
        return json.loads(output)

    def snapshot(self):
        return {
            path.relative_to(self.root): path.read_bytes()
            for path in self.root.rglob("*") if path.is_file()
        }

    def test_initialization_and_protection_of_existing_knowledge(self):
        self.script("init_wiki.py", self.root)
        before = self.snapshot()
        self.assertTrue(self.index.is_file())
        self.assertIn("../sources/knowledge/index.md", (self.wiki / "index.md").read_text())
        self.assertIn("0 warning(s)", self.script("lint_wiki.py", self.wiki))
        self.script("init_wiki.py", self.root)
        self.assertEqual(before, self.snapshot())

        self.index.write_text("# Unsere Planung\n", encoding="utf-8")
        (self.wiki / "log.md").write_text("# Eigener Projektverlauf\n", encoding="utf-8")
        edited = self.snapshot()
        for flags in ([], ["--force"]):
            output = self.script("init_wiki.py", self.root, *flags, success=False)
            self.assertIn("sources/knowledge/index.md", output)
            self.assertEqual(edited, self.snapshot())

    def test_navigation_across_subfolders_and_missing_links(self):
        self.script("init_wiki.py", self.root, "--skip-agent-config")
        self.assertFalse((self.root / "AGENTS.md").exists())
        folder = self.knowledge / "planung"
        folder.mkdir()
        (folder / "fragen und ideen.md").write_text("# Ideen\n", encoding="utf-8")
        self.index.write_text("[Veraltet](alt.md)\n", encoding="utf-8")
        warnings = self.manifest("scan")["warnings"]
        self.assertIn("Broken knowledge link in knowledge/index.md: knowledge/alt.md", warnings)
        self.assertIn("Missing knowledge index: knowledge/planung/index.md", warnings)
        self.assertIn("Not linked from knowledge/index.md: knowledge/planung/index.md", warnings)

        self.index.write_text("[Planung](./planung/index.md)\n", encoding="utf-8")
        (folder / "index.md").write_text(
            "[Ideen](fragen%20und%20ideen.md#ideen)\n", encoding="utf-8",
        )
        self.assertEqual(self.manifest("scan")["warnings"], [])

    def test_initialization_does_not_follow_a_knowledge_symlink(self):
        self.sources.mkdir()
        other = self.root / "other"
        other.mkdir()
        self.knowledge.symlink_to(other, target_is_directory=True)
        self.script("init_wiki.py", self.root, "--force", success=False)
        self.assertEqual(list(other.iterdir()), [])
        self.assertFalse(self.wiki.exists())

    def test_idea_then_decision_preserves_pending_original(self):
        self.script("init_wiki.py", self.root)
        original = self.sources / "original.txt"
        original.write_bytes(b"Unrelated source")
        topic = self.knowledge / "export.md"
        topic.write_text("# Export\n\nOffen bleiben Format und Frist.\n", encoding="utf-8")
        self.index.write_text("[Export](export.md)\n", encoding="utf-8")
        self.assertEqual(
            self.manifest("scan")["pending"],
            ["knowledge/export.md", "knowledge/index.md", "original.txt"],
        )
        self.manifest("mark-processed", "knowledge/index.md", "knowledge/export.md")
        self.assertEqual(self.manifest("scan", "--full")["pending"], ["original.txt"])
        self.assertFalse((self.sources / "decisions/log.md").exists())

        topic.write_text(
            "# Export\n\n[PDF](../decisions/export.md) ist festgelegt. Die Frist bleibt offen.\n",
            encoding="utf-8",
        )
        (self.sources / "decisions/export.md").write_text(
            "[Export](../knowledge/export.md) als PDF\n", encoding="utf-8",
        )
        (self.sources / "decisions/log.md").write_text(
            "## 2026-01-01\n\n* Verwende PDF für den Export\n", encoding="utf-8",
        )
        changed = ["decisions/export.md", "decisions/log.md", "knowledge/export.md"]
        self.assertEqual(self.manifest("scan")["pending"], changed + ["original.txt"])
        (self.wiki / "export.md").write_text(
            "---\ntype: Concept\nsources:\n  - resource: ../sources/knowledge/export.md\n---\n"
            "[PDF-Export](../sources/knowledge/export.md#export)\n",
            encoding="utf-8",
        )
        result = self.manifest("mark-processed", *changed)
        version = (SKILL / "VERSION").read_text().strip()
        self.assertEqual(result["processor_version"], f"maintain-knowledge-wiki/{version}")
        before = self.snapshot()
        self.assertEqual(self.manifest("status")["pending"], ["original.txt"])
        self.assertIn("1 warning(s)", self.script("lint_wiki.py", self.wiki))
        self.assertEqual(before, self.snapshot())
        self.assertEqual(original.read_bytes(), b"Unrelated source")

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skill/maintain-knowledge-wiki"
SCRIPTS = SKILL / "scripts"


class LegacyPathTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix=".legacy-paths-", dir=REPO)
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name)
        self.wiki = self.project / "wiki"
        for directory in ("references", "concepts/references"):
            (self.wiki / directory).mkdir(parents=True)
            (self.wiki / directory / "source.md").write_text("---\ntype: Source\n---\n", encoding="utf-8")
        (self.wiki / "concepts/references/local.md").write_text("---\ntype: Source\n---\n", encoding="utf-8")
        self.index = self.wiki / "index.md"
        self.index.write_text('---\nokf_version: "0.2"\n---\n\n# Index\n', encoding="utf-8")
        (self.wiki / "log.md").write_text("# Wiki Update Log\n", encoding="utf-8")
        (self.wiki / ".source-manifest.json").write_bytes(
            (REPO / "boilerplate/wiki/.source-manifest.json").read_bytes()
        )
        self.concept = self.wiki / "concepts/example.md"
        self.original = (
            "---\ntype: Concept\nresource: references/source.md\n"
            "sources:\n  - {resource: ./references/source.md}\n"
            "  - {resource: references/local.md}\n---\n\n"
            "[Related](references/source.md)\n"
        )
        self.concept.write_text(self.original, encoding="utf-8")

    def run_script(self, script, *args):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / script), *map(str, args)],
            check=False, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_migration_prefers_wiki_root_and_preserves_relative_links(self):
        self.assertIn("0 warning(s)", self.run_script("lint_wiki.py", self.wiki))
        preview = self.run_script("migrate_wiki.py", self.project)
        self.assertIn("→ /references/source.md", preview)
        self.assertEqual(self.concept.read_text(encoding="utf-8"), self.original)

        self.run_script("migrate_wiki.py", self.project, "--apply")
        self.assertEqual(
            self.concept.read_text(encoding="utf-8"),
            self.original.replace("resource: references/source.md", 'resource: "/references/source.md"'),
        )
        self.assertIn('okf_version: "0.3"', self.index.read_text(encoding="utf-8"))
        self.assertIn("0 warning(s)", self.run_script("lint_wiki.py", self.wiki))

    def test_declared_03_resolves_relative_to_containing_file(self):
        (self.wiki / "concepts/references/source.md").unlink()
        self.index.write_text('---\nokf_version: "0.3"\n---\n\n# Index\n', encoding="utf-8")
        output = self.run_script("lint_wiki.py", self.wiki)
        self.assertIn("missing resource -> references/source.md", output)

    def test_project_migration_converts_paths_before_setting_up_knowledge(self):
        (self.project / "wiki.md").write_bytes((REPO / "boilerplate/wiki.md").read_bytes())
        before = self.index.read_bytes()
        preview = self.run_script("migrate_knowledge.py", self.project)
        self.assertIn("→ /references/source.md", preview)
        self.assertEqual(self.index.read_bytes(), before)
        self.assertEqual(self.concept.read_text(), self.original)
        (self.wiki / "concepts/references/local.md").unlink()
        failed = subprocess.run(
            [sys.executable, "-B", SCRIPTS / "migrate_knowledge.py", self.project, "--apply"],
            capture_output=True, text=True,
        )
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("references/local.md", failed.stdout)
        self.assertFalse((self.project / "sources").exists())
        self.assertEqual(self.index.read_bytes(), before)
        self.assertEqual(self.concept.read_text(), self.original)
        (self.wiki / "concepts/references/local.md").write_text("---\ntype: Source\n---\n")
        self.run_script("migrate_knowledge.py", self.project, "--apply")
        self.assertEqual(self.concept.read_text(), self.original.replace(
            "resource: references/source.md", 'resource: "/references/source.md"'))
        self.assertIn('okf_version: "0.3"', self.index.read_text())
        self.assertTrue((self.project / "sources/knowledge/index.md").is_file())
        self.assertIn("0 warning(s)", self.run_script("lint_wiki.py", self.wiki))

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skill/maintain-knowledge-wiki/scripts"


class MigrationOfferTests(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(prefix=".offer-test-", dir=REPO)
        self.addCleanup(area.cleanup)
        self.area = Path(area.name)
        self.state = self.area / "state"
        self.root = self.area / "project"
        shutil.copytree(REPO / "boilerplate", self.root)

    def check(self, *args, root=None, state=None):
        output = subprocess.check_output(
            [sys.executable, "-B", str(SCRIPTS / "check_migration.py"),
             str(root or self.root), *args],
            env=dict(os.environ, XDG_STATE_HOME=str(state or self.state)),
        )
        return json.loads(output)

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() if p.is_file() else None
                for p in self.root.rglob("*")}

    def remove_knowledge(self):
        shutil.rmtree(self.root / "sources/knowledge")
        (self.root / "wiki/index.md").write_text('---\nokf_version: "0.3"\n---\n# Wiki\n')

    def test_check_is_read_only_and_simultaneous_chats_claim_once(self):
        self.remove_knowledge()
        before = self.snapshot()
        for _ in range(2):
            self.assertEqual(self.check()["status"], "available")
        self.assertFalse(self.state.exists())
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: self.check("--claim")["status"], range(4)))
        self.assertCountEqual(results, ["claimed"] + ["already-offered"] * 3)
        self.assertEqual(self.check()["status"], "already-offered")
        self.assertEqual(self.snapshot(), before)
        files = [p for p in self.state.rglob("*") if p.is_file()]
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].read_bytes(), b"")
        self.assertNotIn(self.root.name, files[0].name)

        # Declining an offer must not block a later explicit migration.
        subprocess.check_call(
            [sys.executable, "-B", str(SCRIPTS / "migrate_knowledge.py"), self.root, "--apply"],
            stdout=subprocess.DEVNULL,
        )
        self.assertEqual(self.check("--claim")["status"], "current")

    def test_current_project_and_older_processor_need_no_offer(self):
        manifest = self.root / "wiki/.source-manifest.json"
        data = json.loads(manifest.read_bytes())
        data["files"]["sample.txt"] = {"status": "processed", "processor_version": "0.5.0"}
        manifest.write_text(json.dumps(data))
        before = self.snapshot()
        self.assertEqual(self.check("--claim")["status"], "current")
        self.assertEqual(self.check("--claim", root=self.area)["status"], "not-applicable")
        self.assertFalse(self.state.exists())
        self.assertEqual(self.snapshot(), before)

    def test_already_on_skill_07_gets_format_only_offer(self):
        index = self.root / "wiki/index.md"
        index.write_bytes(index.read_bytes().replace(b"0.3", b"0.2"))
        before = self.snapshot()
        self.assertEqual(self.check()["offer"], ["okf-0.3"])
        self.assertEqual(self.check("--claim")["status"], "claimed")
        self.assertEqual(self.check("--claim")["status"], "already-offered")
        self.assertEqual(self.snapshot(), before)
        self.remove_knowledge()
        self.assertEqual(self.check()["offer"], ["knowledge-0.7"])

    def test_one_combined_offer_covers_both_steps_and_partial_upgrades(self):
        self.remove_knowledge()
        index = self.root / "wiki/index.md"
        index.write_bytes(index.read_bytes().replace(b"0.3", b"0.2"))
        self.assertEqual(self.check()["steps"], ["okf-0.3", "knowledge-0.7"])
        self.assertFalse(self.state.exists())
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: self.check("--claim"), range(4)))
        self.assertEqual([r["offer"] for r in results if r["status"] == "claimed"],
                         [["okf-0.3", "knowledge-0.7"]])
        self.assertEqual(self.check()["offer"], [])
        index.write_bytes(index.read_bytes().replace(b"0.2", b"0.3"))
        self.assertEqual(self.check("--claim")["status"], "already-offered")
        index.write_bytes(index.read_bytes().replace(b"0.3", b"0.2"))
        shutil.copytree(REPO / "boilerplate/sources/knowledge", self.root / "sources/knowledge")
        self.assertEqual(self.check("--claim")["status"], "already-offered")

    def test_existing_07_notice_does_not_hide_new_format_upgrade(self):
        self.remove_knowledge()
        self.assertEqual(self.check("--claim")["offer"], ["knowledge-0.7"])
        index = self.root / "wiki/index.md"
        index.write_bytes(index.read_bytes().replace(b"0.3", b"0.2"))
        self.assertEqual(self.check("--claim")["offer"], ["okf-0.3"])
        self.assertEqual(self.check("--claim")["status"], "already-offered")

    def test_custom_rules_need_confirmation_and_preserve_project(self):
        (self.root / "AGENTS.md").write_text("See wiki.md\n")
        self.assertEqual(self.check("--claim")["status"], "review")
        self.assertFalse(self.state.exists())
        (self.root / "AGENTS.md").write_text("Only write decisions under sources/decisions/.\n")
        before = self.snapshot()
        self.assertEqual(self.check("--claim", "--legacy-policy", "wiki.md")["status"], "unavailable")
        self.assertFalse(self.state.exists())
        flags = ("--legacy-policy", "AGENTS.md")
        self.assertEqual(self.check(*flags)["status"], "available")
        self.assertEqual(self.check("--claim", *flags)["status"], "claimed")
        self.assertEqual(self.check("--claim", *flags)["status"], "already-offered")
        self.assertEqual(self.snapshot(), before)

    def test_missing_tracked_index_and_damaged_collection_are_not_new_setups(self):
        knowledge = self.root / "sources/knowledge"
        (knowledge / "index.md").unlink()
        topic = knowledge / "draft.md"
        topic.write_text("Existing draft")
        self.assertEqual(self.check("--claim")["status"], "unavailable")
        topic.unlink()
        manifest = self.root / "wiki/.source-manifest.json"
        data = json.loads(manifest.read_bytes())
        data["files"]["knowledge/index.md"] = {"status": "missing"}
        manifest.write_text(json.dumps(data))
        self.assertEqual(self.check("--claim")["status"], "unavailable")
        self.assertFalse(self.state.exists())

    def test_local_state_is_never_redirected_into_the_project(self):
        self.remove_knowledge()
        before = self.snapshot()
        self.assertEqual(self.check("--claim", state=self.root / "state")["status"], "unavailable")
        self.state.write_text("Unavailable")
        self.assertEqual(self.check("--claim")["status"], "unavailable")
        self.assertEqual(self.state.read_text(), "Unavailable")
        self.assertEqual(self.snapshot(), before)

    @unittest.skipUnless(shutil.which("git"), "Worktree identity requires Git")
    def test_worktrees_share_offer_but_other_projects_have_their_own(self):
        self.remove_knowledge()
        git = ["git", "-C", str(self.root)]
        subprocess.check_call([*git, "init", "-q"])
        subprocess.check_call([*git, "add", "."])
        subprocess.check_call([*git, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                               "commit", "-qm", "Test project"])
        linked = self.area / "worktree"
        subprocess.check_call([*git, "worktree", "add", "-q", "--detach", str(linked)])
        self.assertEqual(self.check("--claim")["status"], "claimed")
        self.assertEqual(self.check("--claim", root=linked)["status"], "already-offered")
        other = self.root / "subproject"
        shutil.copytree(linked, other, ignore=shutil.ignore_patterns(".git"))
        self.assertEqual(self.check("--claim", root=other)["status"], "claimed")

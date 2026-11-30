from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "shortforge" / "scripts"))

from project_state import Project, SCHEMA_VERSION, StateError, TABLES
from configuration import resolve


class ProjectRefinementTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.draft = self.workspace / "draft.md"
        self.draft.write_text("Synthetic draft", encoding="utf-8")
        self.project = Project(self.workspace, "fixture")

    def status(self):
        return self.project.status()

    def revision(self):
        return self.status()["revision"]

    def record(self, stage, artifact=None, kind=None, **dependencies):
        self.project.record(self.revision(), artifact or stage, kind or stage, stage, self.draft, **dependencies)

    def approve(self, stage, *artifacts):
        self.project.decide(self.revision(), stage, "approve", artifacts, "Reviewer", confirmed=True)

    def task(self, task_id="manual", stage="brief", **options):
        self.project.manual_task(self.revision(), task_id, stage, "local-review",
                                 "Synthetic manual work", "Review the draft", **options)

    def test_patch_preserves_other_values_and_only_stales_related_artifacts(self):
        custom = self.workspace / "channel.json"
        custom.write_text(json.dumps({"schema_version": 1, "id": "custom", "label": "Custom", "config": {
            "content": {"language": "vi", "niche": "science"},
            "voice": {"accent": "Vietnamese"},
            "audience": {"description": "Curious visitors"},
            "visual": {"style": "watercolor"},
        }}), encoding="utf-8")
        self.project.initialize(0, creative=False, channel=custom)
        custom.unlink()
        self.record("brief", domains=["editing@1"])
        self.record("brief", "visual-test", "sample", domains=["visual@1"])
        self.approve("brief", "brief@1", "visual-test@1")
        old = self.status()["configuration"]
        patch = self.workspace / "runtime.json"
        patch.write_text('{"config":{"editing":{"target_duration_ms":42000}}}', encoding="utf-8")
        with self.assertRaisesRegex(StateError, "confirmation"):
            self.project.patch_configuration(self.revision(), "Reviewer", "Timing", patch)
        self.project.patch_configuration(self.revision(), "Reviewer", "Timing", patch, confirmed=True)
        current = self.status()
        config = current["configuration"]
        self.assertEqual(config["base"]["editing"]["target_duration_ms"], 42000)
        self.assertEqual(config["domain_versions"], {**old["domain_versions"], "editing": 2})
        self.assertEqual({k: v for k, v in config["base"].items() if k != "editing"},
                         {k: v for k, v in old["base"].items() if k != "editing"})
        self.assertEqual(config["layers"]["channel"], old["layers"]["channel"])
        self.assertEqual(config["layers"]["patches"][-1]["source"], "runtime.json")
        self.assertEqual(current["stale_artifacts"], ["brief@1"])
        patch.write_text('{"config":{"platform":{"overrides":{"youtube-shorts":{"aspect_ratio":"1:1"}}}}}',
                         encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "youtube-shorts"):
            self.project.patch_configuration(current["revision"], "Reviewer", "Bad platform", patch, confirmed=True)
        self.assertEqual(self.revision(), current["revision"])
        self.project.reconfigure(self.revision(), "Reviewer", "Reset all layers", confirmed=True)
        self.assertEqual(self.status()["configuration"]["base"]["content"]["language"], "en")

    def test_blocking_tasks_prevent_approval_and_require_confirmed_waiver(self):
        self.project.initialize(0, creative=False)
        self.record("brief")
        self.task(blocking=True)
        status = self.status()
        self.assertEqual(status["stages"]["brief"]["status"], "blocked")
        self.assertEqual(status["next"]["task_id"], "manual")
        with self.assertRaisesRegex(StateError, "blocking"):
            self.approve("brief", "brief@1")
        with self.assertRaisesRegex(StateError, "confirmation"):
            self.task(status="waived")
        self.assertEqual(self.revision(), status["revision"])
        self.task(status="waived", reviewer="Reviewer", confirmed=True)
        self.approve("brief", "brief@1")
        self.assertEqual([entry["record"]["status"] for entry in self.status()["manual_task_history"]],
                         ["open", "waived"])

    def test_nonblocking_handoff_can_finish_checkpoints(self):
        self.project.initialize(0, creative=False)
        for stage in ("brief", "research", "script", "direction", "storyboard", "post", "package"):
            self.record(stage)
            artifacts = [f"{stage}@1"]
            if stage == "research":
                self.record("research", "evidence", "evidence")
                artifacts.append("evidence@1")
            if stage == "package":
                self.task(stage=stage)
                self.assertEqual(self.status()["next"]["action"], "review")
            self.approve(stage, *artifacts)
        self.assertEqual(self.status()["next"]["action"], "checkpoints_complete")
        self.assertEqual(self.status()["open_manual_tasks"][0]["task_id"], "manual")

    def test_required_outputs_reopen_completion_after_revision(self):
        self.project.initialize(0, creative=False)
        self.record("brief")
        self.task(blocking=True, requires_output=True)
        with self.assertRaisesRegex(StateError, "requires"):
            self.task(status="done")
        with self.assertRaisesRegex(StateError, "invalid output"):
            self.task(status="done", outputs=["missing@1"])
        self.task(status="done", outputs=["brief@1"])
        self.approve("brief", "brief@1")
        self.record("brief")
        report = self.status()
        self.assertEqual(report["open_manual_tasks"][0]["effective_status"], "output_invalid")
        self.assertEqual(report["stages"]["brief"]["status"], "blocked")
        with self.assertRaisesRegex(StateError, "invalid output"):
            self.task(status="done", outputs=["brief@1"])
        self.assertEqual(self.revision(), report["revision"])
        current = next(row for row in report["artifacts"] if row["ref"] == "brief@2")
        (self.project.root / current["relative_path"]).write_text("Changed", encoding="utf-8")
        with self.assertRaisesRegex(StateError, "invalid output"):
            self.task(status="done", outputs=["brief@2"])
        self.record("brief")
        self.task(status="done", outputs=["brief@3"])
        self.approve("brief", "brief@3")

    def test_completion_without_artifact_requires_a_note(self):
        self.project.initialize(0, creative=False)
        self.task()
        with self.assertRaisesRegex(StateError, "completion note"):
            self.task(status="done")
        self.task(status="done", completion_note="Reviewed the pronunciation with the narrator.")
        self.assertIn("pronunciation", self.status()["manual_task_history"][-1]["record"]["completion_note"])

    def test_retirement_preserves_files_and_invalidates_dependents(self):
        self.project.initialize(0, creative=False)
        self.record("brief")
        self.record("brief", "optional", "reference")
        self.approve("brief", "brief@1", "optional@1")
        self.record("research", depends=["optional@1"])
        self.record("research", "evidence", "evidence")
        self.approve("research", "research@1", "evidence@1")
        self.record("script", depends=["research@1"])
        self.approve("script", "script@1")
        self.record("direction")
        self.approve("direction", "direction@1")
        rev = self.revision()
        with self.assertRaisesRegex(StateError, "confirmation"):
            self.project.retire(rev, "optional@1", "Reviewer", "New concept")
        self.project.retire(rev, "optional@1", "Reviewer", "New concept", confirmed=True)
        status = self.status()
        self.assertEqual(status["stages"]["brief"]["artifact_versions"], ["brief@1"])
        self.assertEqual(status["stages"]["direction"]["status"], "approved")
        self.assertEqual(status["stale_artifacts"], ["research@1", "script@1"])
        retired = next(row for row in status["artifacts"] if row["ref"] == "optional@1")
        self.assertTrue((self.project.root / retired["relative_path"]).is_file())
        with self.assertRaisesRegex(StateError, "retired"):
            self.record("brief", "another", "reference", depends=["optional@1"])
        self.record("brief", "optional", "reference")
        self.assertIn("optional@2", self.status()["stages"]["brief"]["artifact_versions"])
        self.project.retire(self.revision(), "brief@1", "Reviewer", "Replace brief", confirmed=True)
        with self.assertRaisesRegex(StateError, "required"):
            self.approve("brief", "optional@2")

    def test_retiring_new_evidence_requires_a_fresh_waiver(self):
        self.project.initialize(0, creative=False)
        self.record("brief")
        self.approve("brief", "brief@1")
        self.record("research")
        self.project.decide(self.revision(), "research", "skip", ["research@1"], "Reviewer",
                            confirmed=True, reason="Fiction", scope="evidence")
        self.approve("research", "research@1")
        self.record("research", "evidence", "evidence")
        self.approve("research", "research@1", "evidence@1")
        self.project.retire(self.revision(), "evidence@1", "Reviewer", "Replace evidence", confirmed=True)
        with self.assertRaisesRegex(StateError, "evidence"):
            self.approve("research", "research@1")

    def test_explicit_transactional_migration_from_v1(self):
        self.project.root.mkdir(parents=True)
        self.project.artifacts.mkdir()
        with closing(sqlite3.connect(self.project.database)) as db, db:
            for sql in TABLES:
                db.execute(sql)
            db.execute("PRAGMA user_version = 1")
            db.row_factory = sqlite3.Row
            snapshot = Project._snapshot(db, resolve(), {"defaults": {"sha256": "fixture"}})
            db.execute("INSERT INTO project VALUES ('fixture', 7, 'original', 'original', ?)", (snapshot,))
            payload = b"Legacy approved brief"
            (self.project.artifacts / "legacy.md").write_bytes(payload)
            db.execute("INSERT INTO artifacts VALUES ('brief', 1, 'brief', 'brief', 'artifacts/legacy.md', ?, "
                       "'original', '[]', '[]')", (hashlib.sha256(payload).hexdigest(),))
            db.execute("INSERT INTO decisions VALUES (1, 'brief', 'approve', NULL, 'Reviewer', NULL, "
                       "'original', 3, ?)", ('["brief@1"]',))
            db.execute("INSERT INTO manual_tasks VALUES ('legacy', 'brief', 'voice', 'Recorded by hand', "
                       "'Proceed', 'done', '[]', 'original', 'original')")
        with self.assertRaisesRegex(StateError, "migrate.*7"):
            self.status()
        with self.assertRaisesRegex(StateError, "stale"):
            self.project.migrate(6)
        with patch.object(Project, "_advance", side_effect=sqlite3.OperationalError("interrupted")):
            with self.assertRaises(sqlite3.OperationalError):
                self.project.migrate(7)
        with self.assertRaisesRegex(StateError, "migrate.*7"):
            self.status()
        self.project.migrate(7)
        with closing(sqlite3.connect(self.project.database)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], SCHEMA_VERSION)
            self.assertEqual(db.execute("SELECT revision FROM project").fetchone()[0], 8)
            self.assertEqual(db.execute("SELECT blocking, completion_note FROM manual_tasks").fetchone(),
                             (0, "Recorded by hand"))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM manual_task_history").fetchone()[0], 1)
        self.assertEqual(self.status()["stages"]["brief"]["status"], "approved")
        self.assertEqual((self.project.artifacts / "legacy.md").read_bytes(), payload)

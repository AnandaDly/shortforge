from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_configuration import BUNDLE
from project_state import Project, StateError


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name) / "védeo workspace"
        self.workspace.mkdir()
        self.source = self.workspace / "bản nháp.txt"
        self.source.write_text("Synthetic fixture", encoding="utf-8")
        self.project = Project(self.workspace, "sample")
        self.project.initialize(0, creative=False)

    def revision(self):
        return self.project.status()["revision"]

    def record(self, stage, artifact=None, *, depends=(), domains=(), extension=None):
        return self.project.record(self.revision(), artifact or stage, extension or stage, stage,
                                   self.source, depends, domains)

    def decide(self, stage, artifacts, action="approve", **kwargs):
        return self.project.decide(self.revision(), stage, action, artifacts,
                                   "Fixture reviewer", confirmed=True, **kwargs)

    def brief(self):
        self.record("brief")
        self.decide("brief", ["brief@1"])

    def research(self):
        self.record("research")
        self.decide("research", ["research@1"], "skip", reason="Fiction", scope="evidence")
        self.decide("research", ["research@1"])

    def test_initialization_duplicate_invalid_ids_and_revision(self):
        report = self.project.status()
        self.assertEqual(report["revision"], 1)
        self.assertEqual(report["configuration"]["base"]["production"]["mode"], "blueprint")
        self.assertEqual(report["configuration"]["domain_versions"]["voice"], 1)
        self.assertEqual(report["next"]["stage"], "brief")
        with self.assertRaisesRegex(StateError, "already exists"):
            self.project.initialize(0, creative=False)
        for identifier in ("../other", "D:elsewhere", "con", "x/y", "Bad"):
            with self.subTest(identifier=identifier), self.assertRaises(StateError):
                Project(self.workspace, identifier)
        with self.assertRaises(StateError):
            Project(self.workspace, "other").initialize(1)

    def test_snapshot_is_independent_and_reconfiguration_is_targeted(self):
        profile = self.workspace / "channel.json"
        profile.write_text(json.dumps({
            "schema_version": 1, "id": "channel", "label": "Fixture",
            "config": {"voice": {"accent": "fixture"}},
        }), encoding="utf-8")
        self.project = Project(self.workspace, "configured")
        self.project.initialize(0, creative=False, channel=profile)
        profile.unlink()
        old = self.project.status()["configuration"]
        self.assertEqual(old["base"]["voice"]["accent"], "fixture")
        self.assertEqual(old["layers"]["channel"]["id"], "channel")
        self.assertEqual(old["effective_platforms"]["youtube-shorts"], old["base"])
        self.record("brief", domains=["voice@1"])
        self.decide("brief", ["brief@1"])
        with self.assertRaisesRegex(StateError, "confirmation"):
            self.project.reconfigure(self.revision(), "Reviewer", "Changed voice", confirmed=False)
        self.project.reconfigure(self.revision(), "Reviewer", "Changed voice", confirmed=True)
        report = self.project.status()
        self.assertEqual(report["configuration"]["domain_versions"]["voice"], 2)
        self.assertEqual(report["configuration"]["domain_versions"]["visual"], 1)
        self.assertEqual(report["stages"]["brief"]["status"], "stale")
        self.assertEqual(len(report["configuration_history"]), 2)

    def test_version_history_integrity_and_approval(self):
        first = self.record("brief")
        path = self.project.root / first["relative_path"]
        self.assertEqual(first["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        with self.assertRaisesRegex(StateError, "confirmation"):
            self.project.decide(self.revision(), "brief", "approve", ["brief@1"], "Reviewer")
        self.decide("brief", ["brief@1"])
        revision = self.revision()
        self.source.write_text("Revision", encoding="utf-8")
        second = self.record("brief")
        self.assertEqual(second["version"], 2)
        self.assertEqual(path.read_text(encoding="utf-8"), "Synthetic fixture")
        with self.assertRaisesRegex(StateError, "revision"):
            self.project.decide(revision, "brief", "approve", ["brief@1"], "Reviewer", confirmed=True)
        with self.assertRaisesRegex(StateError, "review set"):
            self.decide("brief", ["brief@1"])
        changed = self.project.root / second["relative_path"]
        changed.write_text("Edited", encoding="utf-8")
        self.assertEqual(self.project.status()["integrity_failures"][0]["problem"], "modified")
        with self.assertRaisesRegex(StateError, "integrity"):
            self.decide("brief", ["brief@2"])
        changed.unlink()
        self.assertEqual(self.project.status()["integrity_failures"][0]["problem"], "missing")

    def test_gate_order_rejection_skips_and_modes(self):
        with self.assertRaisesRegex(StateError, "brief"):
            self.record("script")
        with self.assertRaisesRegex(StateError, "inapplicable"):
            self.record("render_qc", "render-qc")
        self.record("brief")
        with self.assertRaisesRegex(StateError, "optional scope"):
            self.decide("brief", ["brief@1"], "skip", reason="Because")
        with self.assertRaisesRegex(StateError, "reason"):
            self.decide("brief", ["brief@1"], "reject")
        self.decide("brief", ["brief@1"], "reject", reason="Refocus")
        self.assertEqual(self.project.status()["stages"]["brief"]["status"], "rejected")
        self.assertEqual(self.project.status()["rejected_artifacts"], ["brief@1"])
        self.record("brief")
        self.decide("brief", ["brief@2"], "request_changes", reason="Clarify the opening")
        self.assertEqual(self.project.status()["stages"]["brief"]["status"], "changes_requested")
        self.decide("brief", ["brief@2"])
        self.record("research")
        with self.assertRaisesRegex(StateError, "evidence"):
            self.decide("research", ["research@1"])
        self.decide("research", ["research@1"], "skip", reason="Fiction", scope="evidence")
        self.assertEqual(self.project.status()["stages"]["research"]["status"], "pending_review")
        self.decide("research", ["research@1"])

    def test_dependency_invalidation_preserves_an_unrelated_approval(self):
        self.brief()
        self.research()
        self.record("script", depends=["research@1"])
        self.decide("script", ["script@1"])
        self.record("direction")
        self.decide("direction", ["direction@1"])
        self.record("storyboard", depends=["script@1", "direction@1"])
        self.decide("storyboard", ["storyboard@1"])
        self.record("research")
        report = self.project.status()
        self.assertEqual(set(report["stale_artifacts"]), {"script@1", "storyboard@1"})
        self.assertEqual(report["stages"]["direction"]["status"], "approved")
        self.assertEqual(report["stages"]["research"]["status"], "stale")
        self.assertEqual(report["next"]["stage"], "research")
        self.assertEqual(report["decisions"][0]["action"], "approve")

    def test_invalid_dependencies_and_concurrent_writes(self):
        for dependency in ("absent@1", "brief@1"):
            with self.assertRaises(StateError):
                self.record("brief", depends=[dependency])
        self.assertEqual(self.revision(), 1)
        def writer(artifact):
            try:
                self.project.record(1, artifact, "brief", "brief", self.source)
                return "success"
            except StateError:
                return "stale"
        with ThreadPoolExecutor(max_workers=2) as executor:
            self.assertCountEqual(executor.map(writer, ("brief-one", "brief-two")), ["success", "stale"])
        self.assertEqual(self.revision(), 2)

    def test_failed_registration_rollback_reports_unregistered_file(self):
        with patch.object(Project, "_advance", side_effect=sqlite3.OperationalError("interrupted")):
            with self.assertRaises(sqlite3.OperationalError):
                self.record("brief")
        report = self.project.status()
        self.assertEqual(report["revision"], 1)
        self.assertEqual(report["artifacts"], [])
        self.assertEqual(len(report["unregistered_files"]), 1)
        self.assertEqual(self.record("brief")["version"], 1)
        with patch.object(Project, "_advance", side_effect=sqlite3.OperationalError("interrupted")):
            with self.assertRaises(sqlite3.OperationalError):
                self.decide("brief", ["brief@1"])
        self.assertEqual(self.project.status()["decisions"], [])
        self.assertEqual(self.revision(), 2)

    def test_full_mode_applies_render_checkpoint(self):
        video = self.workspace / "full.json"
        video.write_text('{"config":{"production":{"mode":"full"}}}', encoding="utf-8")
        self.project.reconfigure(1, "Reviewer", "Review supplied render", confirmed=True, video=video)
        self.assertEqual(self.project.status()["stages"]["render_qc"]["status"], "pending_artifact")
        with self.assertRaisesRegex(StateError, "brief"):
            self.record("render_qc", "render-qc")

    def test_logical_cycle_is_rejected(self):
        self.record("brief")
        self.record("brief", "scope-detail", depends=["brief@1"])
        with self.assertRaisesRegex(StateError, "cycle"):
            self.record("brief", depends=["scope-detail@1"])
        self.assertEqual(self.revision(), 3)

    def test_manual_task_open_and_waived(self):
        task = self.project.manual_task(self.revision(), "voice-recording", "brief",
                                        "voice", "Tool unavailable", "Ask narrator to record", blocking=True)
        self.assertEqual(task["status"], "open")
        self.assertEqual(self.project.status()["open_manual_tasks"][0]["task_id"], "voice-recording")
        self.assertEqual(self.project.status()["next"]["task_id"], "voice-recording")
        self.project.manual_task(self.revision(), "voice-recording", "brief", "voice",
                                 "Reviewer chose text only", "Proceed with captions", status="waived",
                                 reviewer="Reviewer", confirmed=True)
        self.assertEqual(self.project.status()["open_manual_tasks"], [])

    def test_registered_path_rejects_traversal_and_absolute_paths(self):
        artifact = self.record("brief")
        for path in ("../outside.txt", "/outside.txt", "D:/outside.txt", "artifacts/../outside.txt"):
            with self.subTest(path=path):
                self.assertEqual(self.project._integrity({**artifact, "relative_path": path}), "unsafe_path")

    def test_registered_file_symlink_escape(self):
        artifact = self.record("brief")
        path = self.project.root / artifact["relative_path"]
        path.unlink()
        try:
            path.symlink_to(self.source)
        except OSError:
            self.skipTest("Symlink creation unavailable")
        self.assertEqual(self.project.status()["integrity_failures"][0]["problem"], "unsafe_path")

    def test_workspace_rejects_linked_artifact_directory(self):
        outside = self.workspace / "outside"
        outside.mkdir()
        self.project.artifacts.rmdir()
        try:
            if sys.platform == "win32":
                import _winapi

                _winapi.CreateJunction(str(outside), str(self.project.artifacts))
                self.addCleanup(self.project.artifacts.rmdir)
            else:
                self.project.artifacts.symlink_to(outside, target_is_directory=True)
                self.addCleanup(self.project.artifacts.unlink)
        except PermissionError:
            resolve_path = type(self.project.artifacts).resolve

            def redirected(path, *args, **kwargs):
                if path == self.project.artifacts:
                    return outside
                return resolve_path(path, *args, **kwargs)

            self.enterContext(patch.object(type(self.project.artifacts), "resolve", redirected))
        with self.assertRaisesRegex(StateError, "unsafe workspace path"):
            self.project.status()
        with self.assertRaisesRegex(StateError, "unsafe workspace path"):
            self.project.record(1, "brief", "brief", "brief", self.source)
        self.assertEqual(list(outside.iterdir()), [])

    def test_integrity_reports_missing_persisted_dependency(self):
        self.record("brief")
        connection = sqlite3.connect(self.project.database)
        try:
            with connection:
                connection.execute("UPDATE artifacts SET dependencies = ?", ('["missing@1"]',))
        finally:
            connection.close()
        report = self.project.status(validate=True)
        self.assertEqual(report["missing_dependencies"],
                         [{"artifact": "brief@1", "dependencies": ["missing@1"]}])
        self.assertEqual(report["stages"]["brief"]["status"], "stale")

    def test_subprocess_resume_portable_copy_and_read_only(self):
        self.brief()
        destination = self.workspace / "new location"
        destination.mkdir()
        project = Project(destination, "sample")
        shutil.copytree(self.project.root, project.root)
        database = project.root / "state.sqlite3"
        before = (database.read_bytes(), database.stat().st_mtime_ns, sorted(database.parent.iterdir()))
        common = ["--workspace", str(destination), "--project", "sample"]
        for command in ("status", "resume"):
            run = subprocess.run([sys.executable, str(BUNDLE / "scripts" / "shortforge.py"), command,
                                  *common], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            result = json.loads(run.stdout)
            self.assertEqual(result["next"]["stage"], "research")
            self.assertEqual(result["stages"]["brief"]["status"], "approved")
        self.assertEqual(before, (database.read_bytes(), database.stat().st_mtime_ns,
                                  sorted(database.parent.iterdir())))


if __name__ == "__main__":
    unittest.main()

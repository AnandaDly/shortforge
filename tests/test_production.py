import hashlib
from html import unescape
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_configuration import BUNDLE
from configuration import load_json, resolve
from production import caption_text, platform_settings, render_technical, validate_production
from production_export import _readiness, _voice_target, export_package, validate_manifest, validate_project_package
from project_state import Project, StateError
from tools.reproduce_blueprint import GuidedProject, fixture


class ProductionTests(unittest.TestCase):
    def directory_alias(self, alias, target):
        if os.name == "nt":
            result = subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(alias), str(target)],
                                    capture_output=True)
            if result.returncode:
                self.skipTest("Windows junction creation unavailable")
        else:
            try:
                alias.symlink_to(target, target_is_directory=True)
            except OSError:
                self.skipTest("Directory symlink creation unavailable")

    def approved_blueprint(self, workspace):
        workflow = GuidedProject(workspace, "horror-storytelling")
        workflow.post()
        workflow.approve("post", "post")
        workflow.package()
        workflow.approve("package", "package")
        return workflow

    def test_export_and_validate_through_workspace_alias(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            workspace = base / "workspace"
            workspace.mkdir()
            alias = base / "temporary workspace alias"
            self.directory_alias(alias, workspace)
            workflow = self.approved_blueprint(alias)
            self.assertEqual(workflow.project.workspace, workspace)
            output = alias / "handoff"
            self.assertNotEqual(output.absolute(), output.resolve())
            manifest = export_package(workflow.project, output)
            self.assertEqual(manifest, validate_manifest(output))
            self.assertEqual(manifest, validate_manifest(workspace / "handoff"))
            validate_project_package(workflow.project, manifest)
            with self.assertRaises(FileExistsError):
                export_package(workflow.project, workspace / "handoff")
            with self.assertRaisesRegex(ValueError, "outside project state"):
                export_package(workflow.project, alias / ".shortforge" / "unsafe")
            with self.assertRaisesRegex(ValueError, "traversal"):
                export_package(workflow.project, alias / ".." / "elsewhere")
            existing_alias = base / "handoff alias"
            self.directory_alias(existing_alias, workspace / "handoff")
            with self.assertRaises(FileExistsError):
                export_package(workflow.project, existing_alias)
            target = workspace / "handoff" / "youtube-shorts"
            detached = workspace / "detached"
            target.rename(detached)
            self.directory_alias(target, detached)
            with self.assertRaisesRegex(ValueError, "crosses a symlink"):
                validate_manifest(output)

    def test_export_rejects_workspace_link_escape_and_protected_alias(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            workspace = base / "workspace"
            outside = base / "outside"
            workspace.mkdir()
            outside.mkdir()
            workflow = self.approved_blueprint(workspace)
            escape = workspace / "escape"
            protected_alias = base / "project state alias"
            bundle_alias = base / "bundle alias"
            self.directory_alias(escape, outside)
            self.directory_alias(protected_alias, workspace / ".shortforge")
            self.directory_alias(bundle_alias, BUNDLE)
            with self.assertRaisesRegex(ValueError, "outside the workspace"):
                export_package(workflow.project, escape / "unsafe")
            for alias in (protected_alias, bundle_alias):
                with self.subTest(alias=alias), self.assertRaisesRegex(ValueError, "outside project state"):
                    export_package(workflow.project, alias / "unsafe")
            self.assertEqual(list(outside.iterdir()), [])

    @unittest.skipUnless(sys.platform == "darwin", "macOS temporary path check")
    def test_export_through_macos_temporary_directory(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            workspace = Path(directory)
            self.assertNotEqual(workspace, workspace.resolve())
            workflow = self.approved_blueprint(workspace)
            output = workspace / "handoff"
            manifest = export_package(workflow.project, output)
            self.assertEqual(manifest, validate_manifest(output))

    @unittest.skipUnless(os.name == "nt", "Windows path spelling check")
    def test_export_through_windows_extended_path(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory).resolve()
            drive, tail = os.path.splitdrive(str(workspace))
            if len(drive) != 2:
                self.skipTest("Windows local volume unavailable")
            alias = Path("\\\\?\\" + drive.swapcase() + tail)
            self.assertTrue(alias.samefile(workspace))
            workflow = self.approved_blueprint(workspace)
            output = alias / "handoff"
            manifest = export_package(workflow.project, output)
            self.assertEqual(manifest, validate_manifest(output))

    def test_optional_and_waived_tasks_do_not_block_otherwise_ready_target(self):
        _, docs, _ = fixture("horror-storytelling")
        item = docs["package"]["targets"]["youtube-shorts"]
        item["manual_steps"] = []
        for row in docs["package"]["qc"]:
            row["status"] = "pass"
        for asset in docs["post"]["assets"]:
            asset.update(status="available", rights="cleared")
        plan = docs["post"]["timelines"][0]
        plan["captions"].update(timing_basis="measured", verification="verified")
        docs["render_qc"] = {
            "target": "youtube-shorts",
            "technical": {"method": "inspected", "width": 1080, "height": 1920, "frame_rate": 30,
                          "duration_ms": plan["duration_ms"]},
            "checks": [{"id": key, "status": "pass"} for key in ("playback", "sync", "audio")],
        }
        plans = {plan["id"]: plan}
        tasks = [{"blocking": False, "effective_status": "open"},
                 {"blocking": True, "effective_status": "waived"}]
        def publishing():
            return _readiness(docs, plans, tasks)["targets"]["youtube-shorts"]["publishing"]
        self.assertEqual(publishing(), "ready")
        tasks.append({"blocking": True, "effective_status": "open"})
        self.assertEqual(publishing(), "pending")
        tasks.pop()
        docs["post"]["assets"][0]["rights"] = "unknown"
        self.assertEqual(publishing(), "pending")

    def test_release_readiness_requires_planning_but_not_media(self):
        _, docs, config = fixture("horror-storytelling")
        package = docs["package"]
        validate_production(package, docs, config, approving=True)
        timeline = next(row for row in package["qc"] if row["id"] == "timeline")
        for status in ("pending", "not_applicable"):
            timeline["status"] = status
            with self.assertRaisesRegex(ValueError, "planning"):
                validate_production(package, docs, config, approving=True)
        timeline["status"] = "pass"
        next(row for row in package["qc"] if row["id"] == "editorial")["status"] = "pass"
        with self.assertRaisesRegex(ValueError, "reviewer"):
            validate_production(package, docs, config, approving=True)

    def test_manifest_regenerates_required_views(self):
        with tempfile.TemporaryDirectory() as directory:
            workflow = GuidedProject(directory, "stickman-explainer")
            for stage in ("post", "package"):
                getattr(workflow, stage)()
                workflow.approve(stage, stage)
            destination = Path(directory) / "handoff"
            manifest = export_package(workflow.project, destination)
            for name in ("creative/brief-brief@1.txt", "creative/script.json", "post.json", "package.json",
                         "tiktok/script.md", "tiktok/voice-clean.txt", "tiktok/captions-estimated.vtt",
                         "tiktok/storyboard.md", "tiktok/editing.md", "tiktok/sound.md", "tiktok/assets.md",
                         manifest["target_views"]["tiktok"]["image-prompts.txt"], "tiktok/video-prompts.txt"):
                with self.subTest(name=name):
                    path = destination / name
                    original = path.read_bytes()
                    modified = original + b"\n"
                    path.write_bytes(modified)
                    forged = json.loads(json.dumps(manifest))
                    forged["files"][name] = {"sha256": hashlib.sha256(modified).hexdigest(), "bytes": len(modified)}
                    (destination / "manifest.json").write_text(json.dumps(forged), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        validate_manifest(destination)
                    path.unlink()
                    del forged["files"][name]
                    (destination / "manifest.json").write_text(json.dumps(forged), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        validate_manifest(destination)
                    path.write_bytes(original)
            forged = json.loads(json.dumps(manifest))
            forged["source_artifacts"].append(forged["source_artifacts"][0])
            (destination / "manifest.json").write_text(json.dumps(forged), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                validate_manifest(destination)
            forged = {**manifest, "voice_derivatives": {}}
            (destination / "manifest.json").write_text(json.dumps(forged), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "voice_derivatives"):
                validate_manifest(destination)
            self.assertIn("4000", (destination / "tiktok/editing.md").read_text(encoding="utf-8"))
            self.assertIn("00:04.000", (destination / "tiktok/storyboard.md").read_text(encoding="utf-8"))
            self.assertEqual(manifest["readiness"]["planning"], "approved")
            self.assertEqual(manifest["readiness"]["targets"]["tiktok"]["publishing"], "pending")
            self.assertEqual(manifest["readiness"]["targets"]["tiktok"]["media_inspection"]["playback"], "pending")
            validate_project_package(workflow.project, manifest)
            for key, bad in (("project_revision", 999), ("targets", ["tiktok"]), ("mode", "assisted"),
                             ("configuration", {}), ("render_qc", "approved"), ("outstanding_manual_tasks", [{}]),
                             ("readiness", {})):
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "current reviewed project"):
                    validate_project_package(workflow.project, {**manifest, key: bad})

    def test_subtitle_special_characters_round_trip(self):
        spoken = "雪 & <空> — café &amp;"
        track = {"timing_basis": "measured", "verification": "pending",
                 "cues": [{"id": "a", "start_ms": 0, "end_ms": 3000, "text": spoken}]}
        vtt = caption_text(track, "vtt")
        self.assertIn("Measured timings. Alignment verification pending.", vtt)
        for fmt in ("srt", "vtt"):
            self.assertEqual(unescape(caption_text(track, fmt).splitlines()[-1]), spoken)

    def test_render_comparison_and_reviewed_deviations(self):
        _, docs, _ = fixture("horror-storytelling")
        config = resolve(video={"config": {"production": {"mode": "full"}}})
        target = "youtube-shorts"
        duration = docs["post"]["timelines"][0]["duration_ms"]
        qc = {"schema_version": 1, "kind": "render_qc", "target": target, "provenance": "Synthetic record",
              "origin": "supplied", "rights": "cleared", "render_version": "sample@1",
              "observations": ["Synthetic metadata for testing."], "issues": [],
              "technical": {"method": "reported", "source": "Fixture", "width": 1920, "height": 1080,
                            "duration_ms": duration + 900, "frame_rate": 29.97},
              "checks": [{"id": key, "status": "pass", "method": "playback", "note": "Synthetic record only",
                          "reviewer": "Fixture", "observed_at": "2026-12-01", "evidence": "Synthetic test data"}
                         for key in ("playback", "sync", "audio")]}
        registered = {"sample@1": {"kind": "supplied-render"}}
        settings = platform_settings(config, target)
        reported = render_technical(qc, settings, duration)
        self.assertEqual(set(reported["unresolved"]), {"width", "height", "aspect_ratio", "duration_ms"})
        self.assertFalse(reported["complete"])
        with self.assertRaisesRegex(ValueError, "technical mismatches.*aspect_ratio.*duration_ms"):
            validate_production(qc, docs, config, registered=registered, approving=True)
        qc["technical_deviations"] = [
            {"id": "width", "reviewer": "Fixture", "reason": "Synthetic permitted upscale",
             "evidence": "Synthetic deviation record", "observed_at": "2026-12-01"}
        ]
        with self.assertRaisesRegex(ValueError, "inspected mismatches"):
            validate_production(qc, docs, config, registered=registered, approving=True)
        qc["technical"].update(method="inspected", width=1081, height=1920, duration_ms=duration + 100, frame_rate=30.1)
        validate_production(qc, docs, config, registered=registered, approving=True)
        self.assertTrue(render_technical(qc, settings, duration)["complete"])
        qc["target"] = "tiktok"
        with self.assertRaisesRegex(ValueError, "render target"):
            validate_production(qc, docs, config, registered=registered, approving=True)

    def test_measured_captions_need_target_audio_and_exact_verification(self):
        _, docs, config = fixture("horror-storytelling")
        post = docs["post"]
        track = post["timelines"][0]["captions"]
        track.update(timing_basis="measured", alignment_version="narration@1", alignment_source="Manual cue sheet",
                     verification="pending", timing_limitations="Synthetic timings await playback.")
        registered = {"narration@1": {"kind": "media", "stage_id": "post", "suffix": ".wav"}}
        with self.assertRaisesRegex(ValueError, "audio or video source"):
            validate_production(post, docs, config, registered=registered)
        audio = next(row for row in post["assets"] if row["category"] == "dialogue")
        audio.update(status="available", origin="manual", provenance="Synthetic audio inventory",
                     artifact_version="narration@1")
        with self.assertRaisesRegex(ValueError, "exact registered"):
            validate_production(post, docs, config, registered={})
        registered["narration@1"]["suffix"] = ".svg"
        with self.assertRaisesRegex(ValueError, "audio or video source"):
            validate_production(post, docs, config, registered=registered)
        registered["narration@1"]["suffix"] = ".wav"
        validate_production(post, docs, config, registered=registered)
        track.update(verification="verified", verification_evidence={
            "source_version": "narration@2", "targets": ["youtube-shorts"], "reviewer": "Fixture",
            "observed_at": "2026-12-01", "observations": "Synthetic verification record only."})
        with self.assertRaisesRegex(ValueError, "same source"):
            validate_production(post, docs, config, registered=registered)
        track["verification_evidence"]["source_version"] = "narration@1"
        validate_production(post, docs, config, registered=registered)

    def test_complete_blueprint_records(self):
        for name in ("science-documentary", "stickman-explainer", "horror-storytelling"):
            with self.subTest(name=name):
                _, docs, config = fixture(name)
                self.assertEqual(docs["post"]["kind"], "post")
                for key in ("post", "package"):
                    validate_production(docs[key], docs, config)

    def test_captions_and_planned_audio(self):
        _, docs, config = fixture("stickman-explainer")
        post = docs["post"]
        timeline = next(plan for plan in post["timelines"] if plan["id"] == post["targets"]["tiktok"])
        captions = timeline["captions"]
        self.assertTrue(caption_text(captions, "vtt").startswith("WEBVTT\n\nNOTE Estimated"))
        self.assertIn("00:00:00,000 -->", caption_text(captions, "srt"))
        timeline["audio"][0]["end_ms"] = timeline["duration_ms"] + 1
        with self.assertRaisesRegex(ValueError, "bounds"):
            validate_production(post, docs, config)
        timeline["audio"][0]["end_ms"] = timeline["duration_ms"]
        captions["cues"][1]["start_ms"] = captions["cues"][0]["start_ms"]
        with self.assertRaisesRegex(ValueError, "overlap"):
            validate_production(post, docs, config)

    def test_caption_segmentation_preserves_non_space_separated_text(self):
        _, docs, config = fixture("science-documentary")
        docs["script"]["language"] = "ja"
        docs["script"]["segments"][0]["text"] = "空は青い。"
        track = docs["post"]["timelines"][0]["captions"]
        first = track["cues"][0]
        second = {**first, "id": "caption-extra", "start_ms": 2000, "text": "青い。"}
        first.update(end_ms=2000, text="空は")
        track["cues"].insert(1, second)
        validate_production(docs["post"], docs, config)
        second["text"] = "白い。"
        with self.assertRaisesRegex(ValueError, "preserve approved"):
            validate_production(docs["post"], docs, config)

    def test_workflow_refuses_generic_production_placeholder(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Project(directory, "demo")
            project.initialize(0)
            with self.assertRaisesRegex(StateError, "approved"):
                project.record(1, "post", "post", "post", Path(directory) / "placeholder.md")

    def test_complete_guided_blueprints_and_exports(self):
        for name in ("science-documentary", "stickman-explainer", "horror-storytelling"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                workflow = GuidedProject(directory, name)
                with self.assertRaisesRegex(StateError, "production post"):
                    workflow.post(source=Path(directory) / "brief.txt")
                workflow.post()
                workflow.approve("post", "post")
                workflow.package()
                destination = Path(directory) / "creator handoff"
                with self.assertRaisesRegex(ValueError, "explicit approval"):
                    export_package(workflow.project, destination)
                workflow.approve("package", "package")
                manifest = export_package(workflow.project, destination)
                self.assertEqual(manifest, validate_manifest(destination))
                self.assertEqual(manifest["render_qc"], "inapplicable")
                self.assertEqual(set(manifest["targets"]), set(workflow.docs["package"]["targets"]))
                for target in manifest["targets"]:
                    self.assertEqual(manifest["timing"][target]["captions"], "estimated")
                    self.assertTrue((destination / target / "captions-estimated.srt").is_file())
                with self.assertRaises(FileExistsError):
                    export_package(workflow.project, destination)
                with self.assertRaisesRegex(ValueError, "traversal"):
                    export_package(workflow.project, destination / ".." / "another")
                with self.assertRaisesRegex(ValueError, "outside"):
                    export_package(workflow.project, workflow.project.root / "export")
                if name == "stickman-explainer":
                    self.assertIn("00:00:04,000", (destination / "tiktok/captions-estimated.srt").read_text(encoding="utf-8"))
                    self.assertTrue((destination / "youtube-shorts/captions-estimated.vtt").is_file())
                    self.assertIn("selected hook alternate", (destination / "tiktok/script.md").read_text(encoding="utf-8"))
                if name == "horror-storytelling":
                    self.assertEqual(manifest["voice_derivatives"]["youtube-shorts"]["status"], "unavailable")
                if name == "science-documentary":
                    result = subprocess.run([sys.executable, str(BUNDLE / "scripts" / "validate.py"), "package",
                                             "--workspace", directory, "--project", "demo",
                                             "--manifest", str(destination)], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    bad = destination / "manifest.json"
                    forged = load_json(bad)
                    forged["timing"]["youtube-shorts"]["captions"] = "measured"
                    bad.write_text(json.dumps(forged), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "timing differs"):
                        validate_manifest(destination)
                    forged = json.loads(json.dumps(manifest))
                    forged["files"]["../escape.txt"] = {"sha256": "bad", "bytes": 1}
                    bad.write_text(json.dumps(forged), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "unsafe"):
                        validate_manifest(destination)
                    bad.write_text(json.dumps(manifest), encoding="utf-8")
                (destination / "qc.md").write_text("tampered", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "modified"):
                    validate_manifest(destination)
                workflow.record("voice", "storyboard", deps=["script@1"], domains=["voice"])
                self.assertEqual(set(workflow.project.status()["stale_artifacts"]), {"post@1", "package@1"})

    def test_assisted_asset_provenance_blocking_and_handoff(self):
        with tempfile.TemporaryDirectory() as directory:
            workflow = GuidedProject(directory, "science-documentary", "assisted")
            svg = Path(directory) / "ray.svg"
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2 2"><path d="M0 0L2 2"/></svg>',
                           encoding="utf-8")
            workflow.record("media", "post", source=svg, id_="ray-diagram")
            workflow.project.manual_task(workflow.revision, "acquire", "post", "media", "Inputs still needed",
                                         "Capture required takes", blocking=True)
            workflow.project.manual_task(workflow.revision, "follow-up", "post", "editor", "Remaining edit",
                                         "Complete the edit in the selected editor")
            post = workflow.docs["post"]
            post["editor_handoff"] = "Import the SVG and record narration manually before retiming the estimate."
            for asset in post["assets"]:
                asset["task_id"] = "acquire" if asset is post["assets"][0] else "follow-up"
            actual = next(asset for asset in post["assets"] if asset["category"] == "vector-illustration")
            actual.update(status="available", origin="imported", rights="cleared", artifact_version="ray-diagram@1")
            post["capabilities"] = [
                {"id": "local-image", "operation": "Make visuals", "checked_at": "2026-12-01", "origin": "host",
                 "status": "unavailable", "detail": "Manual fallback", "paid": False, "output_versions": []},
                {"id": "optional", "operation": "Optional texture", "checked_at": "2026-12-01", "origin": "host",
                 "status": "failed", "detail": "Tool reported failure", "provider": "Fixture tool", "model": "fixture",
                 "paid": False, "output_versions": []},
                {"id": "svg-intake", "operation": "Register supplied diagram", "checked_at": "2026-12-01",
                 "origin": "user", "status": "succeeded", "detail": "Local SVG imported into project state.",
                 "paid": False, "output_versions": ["ray-diagram@1"]},
            ]
            with self.assertRaisesRegex(StateError, "provenance"):
                workflow.post(source=workflow.save("missing-provenance", post), media=["ray-diagram@1"])
            actual["provenance"] = "Original SVG authored locally in the synthetic fixture."
            actual["rights"] = "restricted"
            workflow.post(source=workflow.save("restricted-post", post), media=["ray-diagram@1"])
            restricted = workflow.docs["package"]
            for check in restricted["qc"]:
                if check["id"] == "rights":
                    check.update(status="pass", reviewer="Synthetic test reviewer", observed_at="2026-12-01",
                                 evidence="Synthetic negative test of an uncleared inventory.")
            for target in restricted["targets"].values():
                next(credit for credit in target["credits"] if credit["asset_id"] == actual["id"])["rights"] = "restricted"
            with self.assertRaisesRegex(ValueError, "uncleared"):
                validate_production(restricted, {"post": post}, workflow.project.status()["configuration"]["base"])
            actual["rights"] = "cleared"
            actual["redistribution"] = {"status": "cleared", "basis": "Original fixture drawing."}
            local = Path(directory) / "local.svg"
            local.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8")
            workflow.record("media", "post", source=local, id_="local-drawing")
            post["assets"].append({**actual, "id": "local-drawing", "artifact_version": "local-drawing@1",
                                   "redistribution": {"status": "restricted", "basis": "Synthetic local-only grant."}})
            for check in restricted["qc"]:
                if check["id"] == "rights":
                    check["status"] = "pending"
            workflow.project.retire(workflow.revision, "post@1", "Fixture reviewer", "Replace rights test",
                                    confirmed=True)
            media_refs = ["ray-diagram@1", "local-drawing@1"]
            workflow.post(source=workflow.save("assisted-post", post), media=media_refs)
            with self.assertRaisesRegex(StateError, "blocking"):
                workflow.project.decide(workflow.revision, "post", "approve", ["post@2", *media_refs],
                                        "Fixture reviewer", confirmed=True)
            workflow.project.manual_task(workflow.revision, "acquire", "post", "media", "Fixture reviewer waived capture",
                                         "Retain the requirement in the handoff", status="waived",
                                         reviewer="Fixture reviewer", confirmed=True)
            workflow.project.decide(workflow.revision, "post", "approve", ["post@2", *media_refs],
                                    "Fixture reviewer", confirmed=True)
            package = workflow.docs["package"]
            for target in package["targets"].values():
                target["credits"].append({"asset_id": "local-drawing", "rights": "cleared",
                                          "text": "Local use only, synthetic fixture."})
                for credit in target["credits"]:
                    if credit["asset_id"] == actual["id"]:
                        credit["rights"] = "cleared"
            workflow.record("package", source=workflow.save("assisted-package", package), deps=["post@2"],
                            domains=["captions", "editing", "platform", "visual"])
            workflow.approve("package", "package")
            handoff = Path(directory) / "assisted"
            manifest = export_package(workflow.project, handoff)
            self.assertEqual(validate_manifest(handoff), manifest)
            self.assertIn("ray-diagram@1", manifest["included_media"])
            self.assertNotIn("local-drawing@1", manifest["included_media"])
            excluded = next(row for row in manifest["media_inventory"] if row["asset_id"] == "local-drawing")
            self.assertEqual(excluded["status"], "excluded")
            self.assertIn("redistribution restricted", excluded["reason"])
            self.assertIn("local-drawing@1", (handoff / "readme.md").read_text(encoding="utf-8"))
            self.assertEqual([task["task_id"] for task in manifest["outstanding_manual_tasks"]], ["follow-up"])
            self.assertEqual([task["task_id"] for task in manifest["waived_manual_tasks"]], ["acquire"])
            self.assertTrue(any(row["status"] == "excluded" and row["version"] is None
                                for row in manifest["media_inventory"]))
            media = next(row for row in workflow.project.status()["artifacts"] if row["ref"] == "ray-diagram@1")
            path = workflow.project.root / media["relative_path"]
            path.write_text("changed", encoding="utf-8")
            self.assertEqual(workflow.project.status()["integrity_failures"][0]["problem"], "modified")
            path.unlink()
            self.assertEqual(workflow.project.status()["integrity_failures"][0]["problem"], "missing")
            self.assertEqual(set(workflow.project.status()["stale_artifacts"]), {"ray-diagram@1", "post@2", "package@1"})

    def test_render_structural_pending_and_media_evidence(self):
        _, docs, _ = fixture("horror-storytelling")
        config = resolve(video={"config": {"production": {"mode": "full"}}})
        qc = {"schema_version": 1, "kind": "render_qc", "target": "youtube-shorts", "provenance": "Supplied",
              "origin": "supplied", "rights": "cleared", "render_version": "render@1",
              "observations": ["Container observed by the fixture; playback uninspected."], "issues": [],
              "checks": [{"id": key, "status": "pending", "method": "human", "note": "Await playback"}
                         for key in ("playback", "sync", "audio")]}
        registered = {"render@1": {"kind": "supplied-render"}}
        validate_production(qc, docs, config, registered=registered)
        with self.assertRaisesRegex(ValueError, "playback evidence"):
            validate_production(qc, docs, config, registered=registered, approving=True)
        qc["checks"][0]["status"] = "pass"
        with self.assertRaisesRegex(ValueError, "actual playback"):
            validate_production(qc, docs, config, registered=registered)

    def test_full_preview_stays_pending_without_an_actual_render(self):
        with tempfile.TemporaryDirectory() as directory:
            workflow = GuidedProject(directory, "horror-storytelling", "full")
            workflow.project.manual_task(workflow.revision, "capture", "post", "editor", "Inputs are planned",
                                         "Capture assets before assembling a preview")
            post = workflow.docs["post"]
            post["editor_handoff"] = "Create the edit and supply a preview for human QC."
            for asset in post["assets"]:
                asset["task_id"] = "capture"
            workflow.post(source=workflow.save("full-post", post))
            workflow.approve("post", "post")
            workflow.package()
            workflow.approve("package", "package")
            revision = workflow.revision
            pretend = Path(directory) / "fake.mp4"
            pretend.write_text("A description of a video", encoding="utf-8")
            with self.assertRaisesRegex(StateError, "container"):
                workflow.record("supplied-render", "render_qc", source=pretend)
            self.assertEqual(workflow.revision, revision)
            manifest = export_package(workflow.project, Path(directory) / "preview-handoff")
            self.assertEqual(manifest["render_qc"], "pending_artifact")
            self.assertIsNone(manifest["render_target"])
            # An intake signature proves neither actual media nor playback.
            pretend.write_bytes(b"\x00\x00\x00\x18ftypisom")
            workflow.record("supplied-render", "render_qc", source=pretend, id_="preview")
            review = {
                "schema_version": 1, "kind": "render_qc", "target": "youtube-shorts", "rights": "unknown",
                "render_version": "preview@1", "origin": "supplied", "provenance": "Synthetic signature",
                "technical": {"method": "reported", "source": "Synthetic test record", "width": 1920, "height": 1080},
                "observations": ["Synthetic header only."], "issues": [],
                "checks": [{"id": key, "status": "pending", "method": "human", "note": "Await actual media"}
                           for key in ("playback", "sync", "audio")],
            }
            workflow.record("render_qc", id_="render-qc", source=workflow.save("pending-review", review),
                            deps=["package@1", "preview@1"], domains=["platform", "production"])
            technical = workflow.project.status()["render_technical"]
            self.assertEqual(technical["method"], "reported")
            self.assertIn("aspect_ratio", technical["unresolved"])
            with self.assertRaisesRegex(StateError, "playback evidence"):
                workflow.approve("render_qc", "render-qc", "preview")
            manifest = export_package(workflow.project, Path(directory) / "still-pending")
            self.assertEqual(manifest["render_qc"], "pending_review")
            self.assertEqual(manifest["readiness"]["targets"]["youtube-shorts"]["media_inspection"]["playback"], "pending")
            self.assertNotIn("preview@1", manifest["included_media"])
            self.assertTrue(any(row["version"] == "preview@1" and row["status"] == "excluded"
                                for row in manifest["media_inventory"]))

    def test_partial_voice_derivative_distinct_from_synthesis(self):
        _, docs, _ = fixture("horror-storytelling")
        voice = docs["voice"]
        turn = voice["turns"][0]
        voice["provider_format"] = {
            "status": "verified", "provider": "Fixture", "model": "fixture", "interface": "fixture",
            "synthesis_tested": False, "entries": [{"target": None, "segment_id": turn["segment_id"],
                                                   "speaker": turn["speaker"], "parts": [{"spoken": turn["text"]}]}],
        }
        _, result = _voice_target(voice, "youtube-shorts")
        self.assertEqual(result["status"], "partial")
        self.assertEqual(len(result["missing"]), 2)
        self.assertFalse(result["synthesis_tested"])

    def test_package_coverage_and_capability_outputs(self):
        _, docs, config = fixture("stickman-explainer")
        docs["package"]["targets"].pop("tiktok")
        with self.assertRaisesRegex(ValueError, "coverage"):
            validate_production(docs["package"], docs, config)
        post = docs["post"]
        post["capabilities"].append({
            "id": "bad-operation", "operation": "Generate footage", "detail": "Missing output",
            "checked_at": "2026-12-01", "status": "succeeded", "origin": "host", "paid": False, "output_versions": [],
        })
        with self.assertRaisesRegex(ValueError, "registered outputs"):
            validate_production(post, docs, config)

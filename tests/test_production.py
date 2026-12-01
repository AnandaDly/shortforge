import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_configuration import BUNDLE
from configuration import load_json, resolve
from production import caption_text, validate_production
from production_export import _voice_target, export_package, validate_manifest
from project_state import Project, StateError


EXAMPLES = BUNDLE / "assets" / "examples"


def fixture(name):
    directory = EXAMPLES / name
    docs = {path.stem: load_json(path) for path in directory.glob("*.json")}
    return directory, docs, resolve(video=docs.pop("video", None))


class GuidedProject:
    def __init__(self, directory, name, mode="blueprint"):
        self.workspace = Path(directory)
        self.example, self.docs, _ = fixture(name)
        video = self.workspace / "settings.json"
        overrides = self.example / "video.json"
        settings = load_json(overrides) if overrides.is_file() else {"config": {}}
        settings["config"]["production"] = {"mode": mode}
        video.write_text(json.dumps(settings), encoding="utf-8")
        self.project = Project(directory, "demo")
        self.project.initialize(0, video=video)
        source = self.workspace / "brief.txt"
        source.write_text("Synthetic reviewer fixture for the selected story.", encoding="utf-8")
        self.record("brief", source=source)
        self.approve("brief", "brief")
        self.record("research", deps=["brief@1"], domains=["content", "audience"])
        research = ["research"]
        if "evidence" in self.docs:
            self.record("evidence", "research")
            research.append("evidence")
        else:
            self.project.decide(self.revision, "research", "skip", ["research@1"], "Fixture reviewer",
                                confirmed=True, reason="Non-factual premise", scope="evidence")
        self.approve("research", *research)
        self.record("script", deps=[f"{name}@1" for name in research],
                    domains=["content", "audience", "editing", "platform", "voice"])
        self.approve("script", "script")
        self.record("direction", domains=["visual"])
        self.approve("direction", "direction")
        storyboard = ["script@1", "direction@1"]
        approved = ["storyboard", "voice"]
        if "continuity" in self.docs:
            self.record("continuity", "storyboard", domains=["visual"])
            approved.append("continuity")
            storyboard.append("continuity@1")
        self.record("storyboard", deps=storyboard, domains=["editing", "platform", "visual"])
        self.record("voice", "storyboard", deps=["script@1"], domains=["voice"])
        self.approve("storyboard", *approved)

    @property
    def revision(self):
        return self.project.status()["revision"]

    def record(self, kind, stage=None, *, deps=(), domains=(), source=None, id_=None):
        self.project.record(self.revision, id_ or kind, kind, stage or kind, source or self.example / f"{kind}.json",
                            deps, [f"{domain}@1" for domain in domains])

    def approve(self, stage, *ids):
        self.project.decide(self.revision, stage, "approve", [f"{id_}@1" for id_ in ids],
                            "Fixture reviewer", confirmed=True)

    def post(self, *, source=None, media=()):
        self.record("post", source=source, deps=["script@1", "storyboard@1", "voice@1", *media],
                    domains=["audio", "captions", "editing", "platform", "production", "visual"])

    def package(self, source=None):
        self.record("package", source=source, deps=["post@1"], domains=["captions", "editing", "platform", "visual"])

    def save(self, name, record):
        path = self.workspace / f"{name}.json"
        path.write_text(json.dumps(record), encoding="utf-8")
        return path


class ProductionTests(unittest.TestCase):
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
                    check["status"] = "pass"
            for target in restricted["targets"].values():
                next(credit for credit in target["credits"] if credit["asset_id"] == actual["id"])["rights"] = "restricted"
            with self.assertRaisesRegex(ValueError, "uncleared"):
                validate_production(restricted, {"post": post}, workflow.project.status()["configuration"]["base"])
            actual["rights"] = "cleared"
            for check in restricted["qc"]:
                if check["id"] == "rights":
                    check["status"] = "pending"
            workflow.project.retire(workflow.revision, "post@1", "Fixture reviewer", "Replace rights test",
                                    confirmed=True)
            workflow.post(source=workflow.save("assisted-post", post), media=["ray-diagram@1"])
            with self.assertRaisesRegex(StateError, "blocking"):
                workflow.project.decide(workflow.revision, "post", "approve", ["post@2", "ray-diagram@1"],
                                        "Fixture reviewer", confirmed=True)
            workflow.project.manual_task(workflow.revision, "acquire", "post", "media", "Fixture reviewer waived capture",
                                         "Retain the requirement in the handoff", status="waived",
                                         reviewer="Fixture reviewer", confirmed=True)
            workflow.project.decide(workflow.revision, "post", "approve", ["post@2", "ray-diagram@1"],
                                    "Fixture reviewer", confirmed=True)
            package = workflow.docs["package"]
            for target in package["targets"].values():
                for credit in target["credits"]:
                    if credit["asset_id"] == actual["id"]:
                        credit["rights"] = "cleared"
            workflow.record("package", source=workflow.save("assisted-package", package), deps=["post@2"],
                            domains=["captions", "editing", "platform", "visual"])
            workflow.approve("package", "package")
            manifest = export_package(workflow.project, Path(directory) / "assisted")
            self.assertIn("ray-diagram@1", manifest["included_media"])
            self.assertEqual([task["task_id"] for task in manifest["outstanding_manual_tasks"]], ["follow-up"])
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

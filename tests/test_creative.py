from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_configuration import BUNDLE
from configuration import load_json, resolve
from creative import CreativeError, estimate_ms, validate_creative
from project_state import Project, StateError


EXAMPLES = BUNDLE / "assets" / "examples"


def load_example(name):
    return {file.stem: load_json(file) for file in (EXAMPLES / name).glob("*.json")
            if file.stem != "video"}


class CreativeTests(unittest.TestCase):
    def test_all_examples_validate_without_network(self):
        for name in ("science-documentary", "stickman-explainer", "horror-storytelling"):
            with self.subTest(example=name):
                data = load_example(name)
                self.assertTrue({"research", "script", "direction", "storyboard", "voice"} <= data.keys())
                for kind, artifact in data.items():
                    validate_creative(artifact, inputs={key: value for key, value in data.items() if key != kind})

    def test_unsupported_assertion_and_missing_hook(self):
        data = load_example("science-documentary")
        data["evidence"]["claims"][0].update(status="unverified", evidence_ids=[])
        with self.assertRaisesRegex(CreativeError, "qualified"):
            validate_creative(data["script"], inputs=data)
        script = data["script"]
        script["selected_hook"] = "missing"
        with self.assertRaisesRegex(CreativeError, "selected_hook"):
            validate_creative(script, inputs=data)

    def test_transcript_and_inaccessible_reference_limits(self):
        direction = load_example("horror-storytelling")["direction"]
        for status in ("inspected", "inaccessible"):
            changed = deepcopy(direction)
            changed["references"] = [{"id": "ref", "kind": "transcript", "access": status,
                                     "locator": "local transcript", "rights": "unknown",
                                     "access_note": "Text only", "modalities": ["text"] if status == "inspected" else []}]
            changed["observations"] = [{"dimension": "lighting", "basis": "observed", "reference_id": "ref",
                                         "locator": "line 1", "note": "Low key", "modality": "visual"}]
            with self.subTest(status=status), self.assertRaisesRegex(CreativeError, "access|modality"):
                validate_creative(changed)

    def test_timing_and_scene_references(self):
        self.assertEqual(estimate_ms(10, 150, 250), 4250)
        data = load_example("stickman-explainer")
        data["storyboard"]["scenes"][0]["segment_ids"] = ["missing"]
        with self.assertRaisesRegex(CreativeError, "segment"):
            validate_creative(data["storyboard"], inputs=data)

    def test_voices_preserve_spoken_words_and_names(self):
        data = load_example("horror-storytelling")
        self.assertGreater(len(data["voice"]["casting"]), 1)
        self.assertEqual(data["voice"]["provider_format"]["status"], "unavailable")
        data["voice"]["turns"][0]["text"] += " An added line."
        with self.assertRaisesRegex(CreativeError, "spoken"):
            validate_creative(data["voice"], inputs=data)

    def test_platform_variants_are_checked_against_effective_limits(self):
        data = load_example("stickman-explainer")
        config = resolve(video=load_json(EXAMPLES / "stickman-explainer" / "video.json"))
        validate_creative(data["script"], inputs=data, config=config)
        validate_creative(data["storyboard"], inputs=data, config=config)
        data["script"]["variants"] = {}
        with self.assertRaisesRegex(CreativeError, "tiktok"):
            validate_creative(data["script"], inputs=data, config=config)

    def test_standalone_cli_validates_without_creating_project_state(self):
        fixture = EXAMPLES / "science-documentary"
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(BUNDLE / "scripts" / "validate.py"), "creative",
                 str(fixture / "script.json"), "--input", str(fixture / "evidence.json")],
                cwd=directory, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(list(Path(directory).iterdir()), [])
            self.assertGreaterEqual(len(load_example("science-documentary")["script"]["hooks"]), 2)

    def test_guided_contract_rejects_placeholder(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            project = Project(workspace, "story")
            project.initialize(0)
            brief = workspace / "brief.md"
            brief.write_text("Synthetic brief", encoding="utf-8")
            project.record(1, "brief", "brief", "brief", brief)
            project.decide(2, "brief", "approve", ["brief@1"], "Fixture reviewer", confirmed=True)
            with self.assertRaisesRegex(StateError, "creative"):
                project.record(3, "research", "research", "research", brief)
            self.assertEqual(project.status()["revision"], 3)

    def test_guided_science_and_fiction_with_targeted_revision(self):
        for name in ("science-documentary", "horror-storytelling"):
            with self.subTest(example=name), tempfile.TemporaryDirectory() as directory:
                workspace = Path(directory)
                project = Project(workspace, "story")
                project.initialize(0)
                brief = workspace / "brief.md"
                brief.write_text("Synthetic fixture for structural review", encoding="utf-8")
                fixture = EXAMPLES / name

                def record(kind, stage=None, dependencies=(), domains=(), source=None):
                    project.record(project.status()["revision"], kind, kind, stage or kind,
                                   source or (brief if kind == "brief" else fixture / f"{kind}.json"),
                                   dependencies, domains)

                def review(stage, *artifacts, action="approve", **notes):
                    project.decide(project.status()["revision"], stage, action, artifacts,
                                   "Synthetic reviewer", confirmed=True, **notes)

                record("brief")
                review("brief", "brief@1")
                record("research")
                links = ["research@1"]
                if name == "science-documentary":
                    with self.assertRaisesRegex(StateError, "require evidence"):
                        review("research", *links, action="skip", reason="Try skipping", scope="evidence")
                    record("evidence", "research")
                    links.append("evidence@1")
                else:
                    review("research", *links, action="skip", reason="Fictional premise", scope="evidence")
                review("research", *links)
                domains = ["editing@1", "platform@1"]
                with self.assertRaisesRegex(StateError, "research"):
                    record("script", domains=domains)
                record("script", dependencies=links, domains=domains)
                review("script", "script@1")
                record("direction")
                review("direction", "direction@1")
                storyboard_deps = ["script@1", "direction@1"]
                if name == "horror-storytelling":
                    record("continuity", "storyboard")
                    storyboard_deps.append("continuity@1")
                record("storyboard", dependencies=storyboard_deps, domains=domains)
                reviewed = ["storyboard@1"] + (["continuity@1"] if name == "horror-storytelling" else [])
                self.assertIn("voice", project.status()["next"]["missing_kinds"])
                with self.assertRaisesRegex(StateError, "voice"):
                    review("storyboard", *reviewed)
                record("voice", "storyboard", ["script@1"])
                review("storyboard", *reviewed, "voice@1")
                changed_voice = load_json(fixture / "voice.json")
                changed_voice["direction"] = "Let the scene change land before adding emphasis."
                voice_revision = workspace / "voice-revision.json"
                voice_revision.write_text(json.dumps(changed_voice), encoding="utf-8")
                record("voice", "storyboard", ["script@1"], source=voice_revision)
                status = project.status()
                self.assertEqual(status["stages"]["direction"]["status"], "approved")
                self.assertIn("storyboard@1", status["stages"]["storyboard"]["artifact_versions"])
                self.assertEqual(status["stale_artifacts"], [])
                record("script", dependencies=links, domains=domains)
                status = project.status()
                self.assertEqual(status["stale_artifacts"], ["storyboard@1", "voice@2"])
                self.assertEqual(status["stages"]["direction"]["status"], "approved")

    def test_legacy_adoption_preserves_history_and_reopens_creative_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            project = Project(workspace, "legacy")
            project.initialize(0, creative=False)
            source = workspace / "placeholder"
            source.write_text("fixture", encoding="utf-8")
            project.record(1, "brief", "brief", "brief", source)
            project.decide(2, "brief", "approve", ["brief@1"], "Reviewer", confirmed=True)
            project.record(3, "research", "research", "research", source)
            project.decide(4, "research", "skip", ["research@1"], "Reviewer", reason="Fiction",
                           scope="evidence", confirmed=True)
            project.decide(5, "research", "approve", ["research@1"], "Reviewer", confirmed=True)
            project.enable_creative(6)
            status = project.status()
            self.assertEqual(status["stages"]["brief"]["status"], "approved")
            self.assertEqual(status["stages"]["research"]["status"], "stale")
            self.assertEqual(len(status["decisions"]), 3)

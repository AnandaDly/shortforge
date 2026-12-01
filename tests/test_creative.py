from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_configuration import BUNDLE
from configuration import load_json, resolve
from creative import CreativeError, estimate_ms, validate_creative, timing_advisories
from creative_export import export_creative
from project_state import Project, StateError


EXAMPLES = BUNDLE / "assets" / "examples"


def load_example(name):
    return {file.stem: load_json(file) for file in (EXAMPLES / name).glob("*.json")
            if file.stem not in ("video", "post", "package")}


class CreativeTests(unittest.TestCase):
    def test_realization_checks_opening_ids_and_spoken_text(self):
        data = load_example("science-documentary")
        script = data["script"]
        self.assertEqual(script["schema_version"], 2)
        realization = script["hook_realization"]
        realization["segment_ids"] = ["missing"]
        with self.assertRaisesRegex(CreativeError, "hook segment"):
            validate_creative(script, inputs=data)
        realization["segment_ids"] = [script["segments"][0]["id"]]
        script["hooks"][1]["opening"] = "A different spoken line."
        with self.assertRaisesRegex(CreativeError, "spoken hook"):
            validate_creative(script, inputs=data)
        realization["mode"] = "visual"
        validate_creative(script, inputs=data)

    def test_timing_advisories_respect_intentional_silence(self):
        script = load_example("stickman-explainer")["script"]
        config = resolve(video=load_json(EXAMPLES / "stickman-explainer" / "video.json"))
        script.pop("runtime_intent", None)
        segment = script["segments"][0]
        segment.update(text="", spoken_units=0, speaker=None, pause_ms=0)
        segment.pop("timing_intent", None)
        messages = timing_advisories(script, config)
        self.assertTrue(any("silent" in message for message in messages))
        self.assertTrue(any("unused" in message for message in messages))
        segment["timing_intent"] = "Hold the escaping note on screen until it lands."
        self.assertFalse(any("silent" in message for message in timing_advisories(script, config)))

    def test_asset_category_and_required_prompts(self):
        data = load_example("horror-storytelling")
        board = data["storyboard"]
        scene = board["scenes"][0]
        scene["asset"]["category"] = "made-up"
        with self.assertRaisesRegex(CreativeError, "asset category"):
            validate_creative(board, inputs=data)
        for category, field in (("ai-image", "image_prompt"), ("ai-video", "video_prompt")):
            scene["asset"]["category"] = category
            scene.pop(field, None)
            with self.subTest(category=category), self.assertRaisesRegex(CreativeError, field):
                validate_creative(board, inputs=data)
        scene["asset"] = {"category": "mixed", "description": "Original take with a generated insert.",
                          "requirements": [{"category": "original-footage", "description": "Film the hall."},
                                           {"category": "ai-image", "description": "Create the insert."}]}
        with self.assertRaisesRegex(CreativeError, "image_prompt"):
            validate_creative(board, inputs=data)
        scene["image_prompt"] = "Vertical insert of a closed latch under cool practical light."
        validate_creative(board, inputs=data)

    def test_voice_derivative_and_exports_preserve_spoken_text(self):
        data = load_example("horror-storytelling")
        voice = data["voice"]
        turn = voice["turns"][0]
        voice["provider_format"] = {
            "status": "verified", "provider": "ElevenLabs", "model": "Eleven v4", "interface": "Text to Dialogue",
            "source_url": "https://elevenlabs.io/docs/overview/capabilities/text-to-dialogue",
            "verified_at": "2026-11-30", "limitations": "Documentation only. Audition in the intended interface.",
            "synthesis_tested": False,
            "entries": [{"target": None, "segment_id": turn["segment_id"], "speaker": turn["speaker"],
                         "parts": [{"cue": "[quietly] "}, {"spoken": turn["text"]}]}],
        }
        validate_creative(voice, inputs=data)
        self.assertIn(turn["text"], export_creative(voice, "clean"))
        self.assertNotIn("[quietly]", export_creative(voice, "clean"))
        self.assertIn("[quietly]", export_creative(voice, "provider"))
        voice["provider_format"]["entries"][0]["parts"][1]["spoken"] = "Unapproved rewrite"
        with self.assertRaisesRegex(CreativeError, "approved spoken"):
            validate_creative(voice, inputs=data)

    def test_legacy_script_storyboard_and_voice_still_validate(self):
        data = load_example("horror-storytelling")
        for document in data.values():
            document["schema_version"] = 1
        data["script"].pop("hook_realization")
        for scene in data["storyboard"]["scenes"]:
            scene["asset_source"] = scene.pop("asset")["description"]
        data["voice"]["provider_format"] = {
            "status": "verified", "provider": "Example", "model": "Example speech", "interface": "TTS",
            "source_url": "https://example.com/docs", "verified_at": "2026-11-30", "derivative": "Legacy copy",
        }
        for kind, artifact in data.items():
            validate_creative(artifact, inputs={key: value for key, value in data.items() if key != kind})
        self.assertIn("Reconcile", export_creative(data["voice"], "provider"))

    def test_sample_handoffs_match_their_structured_source(self):
        order = ("research", "evidence", "script", "direction", "continuity", "storyboard", "voice")
        for name in ("science-documentary", "stickman-explainer", "horror-storytelling"):
            with self.subTest(name=name):
                data = load_example(name)
                document = (EXAMPLES / name / "HANDOFF.md").read_text(encoding="utf-8")
                self.assertEqual(document.split("\n\n", 2)[2],
                                 "\n\n".join(export_creative(data[kind]).rstrip() for kind in order if kind in data) + "\n")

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
                with self.assertRaisesRegex(StateError, "approved brief"):
                    record("research", domains=["content@1", "audience@1"])
                with self.assertRaisesRegex(StateError, "audience"):
                    record("research", dependencies=["brief@1"], domains=["content@1"])
                record("research", dependencies=["brief@1"], domains=["content@1", "audience@1"])
                links = ["research@1"]
                if name == "science-documentary":
                    with self.assertRaisesRegex(StateError, "require evidence"):
                        review("research", *links, action="skip", reason="Try skipping", scope="evidence")
                    record("evidence", "research")
                    links.append("evidence@1")
                else:
                    review("research", *links, action="skip", reason="Fictional premise", scope="evidence")
                review("research", *links)
                domains = ["editing@1", "platform@1", "content@1", "audience@1", "voice@1"]
                with self.assertRaisesRegex(StateError, "research"):
                    record("script", domains=domains)
                with self.assertRaisesRegex(StateError, "voice"):
                    record("script", dependencies=links, domains=domains[:-1])
                record("script", dependencies=links, domains=domains)
                review("script", "script@1")
                record("direction", domains=["visual@1"])
                review("direction", "direction@1")
                storyboard_deps = ["script@1", "direction@1"]
                if name == "horror-storytelling":
                    record("continuity", "storyboard", domains=["visual@1"])
                    storyboard_deps.append("continuity@1")
                with self.assertRaisesRegex(StateError, "visual"):
                    record("storyboard", dependencies=storyboard_deps, domains=["editing@1", "platform@1"])
                record("storyboard", dependencies=storyboard_deps, domains=["editing@1", "platform@1", "visual@1"])
                reviewed = ["storyboard@1"] + (["continuity@1"] if name == "horror-storytelling" else [])
                self.assertIn("voice", project.status()["next"]["missing_kinds"])
                with self.assertRaisesRegex(StateError, "voice"):
                    review("storyboard", *reviewed)
                record("voice", "storyboard", ["script@1"], ["voice@1"])
                review("storyboard", *reviewed, "voice@1")
                if name == "science-documentary":
                    self._check_patch_invalidation(project, workspace)
                changed_voice = load_json(fixture / "voice.json")
                changed_voice["direction"] = "Let the scene change land before adding emphasis."
                voice_revision = workspace / "voice-revision.json"
                voice_revision.write_text(json.dumps(changed_voice), encoding="utf-8")
                record("voice", "storyboard", ["script@1"], ["voice@1"], source=voice_revision)
                status = project.status()
                self.assertEqual(status["stages"]["direction"]["status"], "approved")
                self.assertIn("storyboard@1", status["stages"]["storyboard"]["artifact_versions"])
                self.assertEqual(status["stale_artifacts"], [])
                record("script", dependencies=links, domains=domains)
                status = project.status()
                self.assertEqual(status["stale_artifacts"], ["storyboard@1", "voice@2"])
                self.assertEqual(status["stages"]["direction"]["status"], "approved")

    def _check_patch_invalidation(self, project, workspace):
        changes = [
            ({"content": {"language": "vi"}}, {"research@1", "script@1", "storyboard@1", "voice@1"}),
            ({"voice": {"words_per_minute": 160}}, {"script@1", "storyboard@1", "voice@1"}),
            ({"visual": {"style": "watercolor"}}, {"direction@1", "storyboard@1"}),
            ({"platform": {"overrides": {"youtube-shorts": {"target_duration_ms": 26000}}}},
             {"script@1", "storyboard@1", "voice@1"}),
        ]
        for index, (change, stale) in enumerate(changes):
            with self.subTest(change=change):
                copied = workspace / f"copy-{index}"
                copied.mkdir()
                branch = Project(copied, "story")
                shutil.copytree(project.root, branch.root)
                patch = copied / "patch.json"
                patch.write_text(json.dumps({"config": change}), encoding="utf-8")
                branch.patch_configuration(branch.status()["revision"], "Reviewer", "Synthetic setting change",
                                           patch, confirmed=True)
                self.assertEqual(set(branch.status()["stale_artifacts"]), stale)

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

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


BUNDLE = Path(__file__).resolve().parents[1] / "skills" / "shortforge"
sys.path.insert(0, str(BUNDLE / "scripts"))

from configuration import ConfigurationError, load_json, merge, resolve, validate_layer


def profile(config=None, preset_id="cinematic-documentary"):
    return {
        "schema_version": 1,
        "id": "sample-channel",
        "label": "Sample channel",
        "preset_id": preset_id,
        "config": config or {},
    }


class ConfigurationTests(unittest.TestCase):
    def test_defaults_and_all_presets_resolve(self):
        defaults = resolve()
        self.assertEqual(defaults["production"]["mode"], "blueprint")
        self.assertEqual(set(defaults), {
            "content", "audience", "visual", "voice", "audio",
            "editing", "captions", "platform", "production",
        })
        expected = {
            "cinematic-documentary", "faceless-horror", "stickman-explainer",
            "motion-graphics", "gaming-storytelling", "tech-explainer",
            "3d-character-storytelling",
        }
        presets = BUNDLE / "assets" / "presets"
        self.assertEqual({path.stem for path in presets.glob("*.json")}, expected)
        for preset_id in expected:
            with self.subTest(preset_id=preset_id):
                resolved = resolve(preset_id=preset_id)
                self.assertNotEqual(resolved["visual"]["style"], defaults["visual"]["style"])

    def test_template_and_channel_preset_are_compatible(self):
        template = load_json(BUNDLE / "assets" / "profile-template.json")
        self.assertEqual(resolve(channel=template)["visual"]["style"],
                         resolve(preset_id=template["preset_id"])["visual"]["style"])

    def test_precedence_and_video_overrides(self):
        preset = resolve(preset_id="cinematic-documentary")
        channel = profile({"visual": {"lighting": "channel light"},
                           "content": {"niche": "biology"}})
        resolved = resolve(channel=channel, video={
            "config": {"visual": {"lighting": "video light"}, "content": {"niche": "physics"}}
        })
        self.assertEqual(resolved["visual"]["lighting"], "video light")
        self.assertEqual(resolved["visual"]["style"], preset["visual"]["style"])
        self.assertEqual(resolved["content"]["niche"], "physics")
        alternative = resolve(channel=channel, preset_id="faceless-horror")
        self.assertEqual(alternative["visual"]["style"],
                         resolve(preset_id="faceless-horror")["visual"]["style"])
        self.assertEqual(alternative["visual"]["lighting"], "channel light")

    def test_nested_merge_keeps_siblings_and_inputs(self):
        original = {"visual": {"resolution": {"width": 1080, "height": 1920}}}
        snapshot = copy.deepcopy(original)
        result = merge(original, {"visual": {"resolution": {"height": 2560}}})
        self.assertEqual(result["visual"]["resolution"], {"width": 1080, "height": 2560})
        self.assertEqual(original, snapshot)

    def test_arrays_replace_and_clear(self):
        channel = profile({"content": {"topics": ["old", "another"]}})
        for topics in (["new"], []):
            with self.subTest(topics=topics):
                resolved = resolve(channel=channel, video={"config": {"content": {"topics": topics}}})
                self.assertEqual(resolved["content"]["topics"], topics)

    def test_empty_objects_do_not_introduce_optional_sections(self):
        video = {"config": {"visual": {"resolution": {}}, "platform": {"overrides": {"tiktok": {}}}}}
        self.assertEqual(resolve(video=video), resolve())

    def test_custom_preset_can_satisfy_a_profile_reference(self):
        preset = {"schema_version": 1, "id": "custom", "label": "Custom",
                  "config": {"visual": {"style": "watercolor"}}}
        self.assertEqual(resolve(channel=profile(preset_id="custom"), preset=preset)["visual"]["style"],
                         "watercolor")

    def test_profile_ids_reject_trailing_newlines(self):
        with self.assertRaisesRegex(ConfigurationError, "channel.id"):
            validate_layer({**profile(), "id": "channel\n"}, "channel")

    def test_bad_types_null_unknown_fields_and_schema_version(self):
        cases = [
            ({"config": {"editing": {"target_duration_ms": True}}}, "target_duration_ms"),
            ({"config": {"visual": {"palette": None}}}, "palette"),
            ({"config": {"voice": {"surprise": "x"}}}, "surprise"),
            ({"config": {"unknown": {}}}, "unknown"),
            ({"config": {}, "preset_id": "faceless-horror"}, "preset_id"),
        ]
        for value, field in cases:
            with self.subTest(field=field), self.assertRaisesRegex(ConfigurationError, field):
                validate_layer(value, "video")
        for version in (2, True, "1", 1.0):
            with self.subTest(version=version), self.assertRaisesRegex(ConfigurationError, "schema_version"):
                validate_layer({**profile(), "schema_version": version}, "channel")

    def test_optional_fields_and_resolved_pairs(self):
        channel = profile({
            "content": {"hook_preferences": ["curiosity"], "storytelling_frameworks": ["what-if"]},
            "audience": {"motivations": ["learn quickly"]},
            "visual": {"resolution": {"width": 1080}, "frame_rate": 29.97},
            "voice": {"provider_voice": {"provider": "example"}, "words_per_minute": 140},
            "audio": {"ambient": "room tone"},
            "editing": {"shot_duration": {"min_ms": 1000}},
            "captions": {"font": "Sans", "color": "#FFFFFF", "position": "lower third"},
            "platform": {"overrides": {"tiktok": {"resolution": {"width": 720}}}},
            "production": {"budget": {"currency": "USD", "max_minor_units": 0}},
        })
        video = {"config": {
            "visual": {"resolution": {"height": 1920}},
            "voice": {"provider_voice": {"voice_id": "preferred"}},
            "editing": {"shot_duration": {"max_ms": 2000}},
            "platform": {"overrides": {"tiktok": {"resolution": {"height": 1280}}}},
        }}
        resolved = resolve(channel=channel, video=video)
        self.assertEqual(resolved["visual"]["resolution"], {"width": 1080, "height": 1920})
        self.assertEqual(resolved["platform"]["overrides"]["tiktok"]["resolution"]["height"], 1280)
        with self.assertRaisesRegex(ConfigurationError, "resolution"):
            resolve(channel=channel)
        with self.assertRaisesRegex(ConfigurationError, "shot_duration"):
            resolve(channel=profile({"editing": {"shot_duration": {"min_ms": 2000, "max_ms": 1000}}}))

    def test_invalid_preferences_and_missing_preset(self):
        for config in (
            {"visual": {"aspect_ratio": "0:16"}},
            {"visual": {"frame_rate": float("inf")}},
            {"voice": {"speakers": [{"id": "speaker"}]}},
            {"voice": {"speakers": [{"id": "s", "role": "a"}, {"id": "s", "role": "b"}]}},
            {"production": {"budget": {"currency": "usd", "max_minor_units": -1}}},
            {"platform": {"overrides": {"unknown": {}}}},
            {"platform": {"targets": ["tiktok", "tiktok"]}},
        ):
            with self.subTest(config=config), self.assertRaises(ConfigurationError):
                validate_layer({"config": config}, "video")
        with self.assertRaisesRegex(ConfigurationError, "unknown preset"):
            resolve(channel=profile(preset_id="missing-style"))

    def test_explicit_preset_overrides_unavailable_channel_preset(self):
        channel = profile(preset_id="unavailable-style")
        resolved = resolve(channel=channel, preset_id="faceless-horror")
        self.assertEqual(resolved["visual"], resolve(preset_id="faceless-horror")["visual"])
        custom = {"schema_version": 1, "id": "custom", "label": "Custom",
                  "config": {"visual": {"style": "watercolor"}}}
        self.assertEqual(resolve(channel=channel, preset=custom)["visual"]["style"], "watercolor")

    def test_cli_emits_json_and_reports_errors_from_another_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "video overrides.json"
            video.write_text('{"config":{"content":{"niche":"âm thanh"}}}', encoding="utf-8")
            command = [sys.executable, str(BUNDLE / "scripts" / "validate.py")]
            result = subprocess.run([*command, "resolve", "--video", video.name],
                                    cwd=directory, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["content"]["niche"], "âm thanh")
            for bad_json, message in (('{"config":{},"config":{}}', "duplicate"),
                                      ("null", "expected a JSON object")):
                with self.subTest(bad_json=bad_json):
                    video.write_text(bad_json, encoding="utf-8")
                    result = subprocess.run([*command, "resolve", "--video", video.name],
                                            cwd=directory, capture_output=True, text=True, encoding="utf-8")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(message, result.stderr)


if __name__ == "__main__":
    unittest.main()

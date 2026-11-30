import copy
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_configuration import BUNDLE, profile
import configuration
from configuration import ConfigurationError, load_json, resolve


class ProductionSettingsTests(unittest.TestCase):
    def test_provisional_defaults(self):
        settings = resolve()
        self.assertEqual(settings["visual"]["aspect_ratio"], "9:16")
        self.assertEqual(settings["visual"]["resolution"], {"width": 1080, "height": 1920})
        self.assertEqual(settings["visual"]["frame_rate"], 30)
        self.assertEqual(settings["voice"]["words_per_minute"], 150)
        self.assertEqual(settings["captions"]["max_lines"], 2)
        self.assertEqual(settings["editing"]["target_duration_ms"], 30000)
        self.assertEqual(settings["production"], {"mode": "blueprint", "allow_optional_tools": False})

    def test_partial_resolution_override_resolves_after_all_layers(self):
        channel = profile({"visual": {"aspect_ratio": "18:32", "resolution": {"width": 720}}})
        with self.assertRaisesRegex(ConfigurationError, "aspect_ratio.*resolution"):
            resolve(channel=channel)
        settings = resolve(channel=channel, video={"config": {"visual": {"resolution": {"height": 1280}}}})
        self.assertEqual(settings["visual"]["resolution"], {"width": 720, "height": 1280})
        self.assertEqual(settings["visual"]["aspect_ratio"], "18:32")

    def test_shot_bounds_and_advisory(self):
        with self.assertRaisesRegex(ConfigurationError, "min_ms.*target_duration_ms"):
            resolve(video={"config": {"editing": {"shot_duration": {"min_ms": 30001}}}})
        settings = resolve(video={"config": {"editing": {"shot_duration": {"max_ms": 30001}}}})
        self.assertIn("max_ms", configuration.editorial_advisory(settings))
        self.assertIsNone(configuration.editorial_advisory(resolve()))

    def test_empty_provider_voice_keeps_inherited_settings(self):
        voice = {"provider": "example", "voice_id": "demo"}
        settings = resolve(
            channel=profile({"voice": {"provider_voice": voice}}),
            video={"config": {"voice": {"provider_voice": {}}}},
        )
        self.assertEqual(settings["voice"]["provider_voice"], voice)

    def test_platform_resolution_validates_and_preserves_base(self):
        base = resolve(video={"config": {
            "platform": {"targets": ["tiktok", "youtube-shorts"], "overrides": {"tiktok": {
                "aspect_ratio": "1:1", "resolution": {"width": 768, "height": 768},
                "frame_rate": 24, "target_duration_ms": 20000,
                "cta_style": "ask a question", "caption_style": "minimal",
            }}},
        }})
        original = copy.deepcopy(base)
        effective = configuration.resolve_platform(base, "tiktok")
        self.assertEqual(effective["visual"]["frame_rate"], 24)
        self.assertEqual(effective["visual"]["resolution"], {"width": 768, "height": 768})
        self.assertEqual(effective["editing"]["target_duration_ms"], 20000)
        self.assertEqual(effective["content"]["cta_style"], "ask a question")
        self.assertEqual(effective["captions"]["style"], "minimal")
        effective["visual"]["resolution"]["width"] = 1
        effective["platform"]["targets"].clear()
        self.assertEqual(base, original)
        self.assertEqual(configuration.resolve_platform(base, "youtube-shorts"), base)
        for target, message in (("unknown", "unsupported"), ("instagram-reels", "not selected")):
            with self.subTest(target=target), self.assertRaisesRegex(ConfigurationError, message):
                configuration.resolve_platform(base, target)

    def test_selected_platform_rejects_conflicting_resolution_and_short_runtime(self):
        for override, message in (
            ({"resolution": {"width": 720}}, "aspect_ratio.*resolution"),
            ({"target_duration_ms": 999}, "min_ms.*target_duration_ms"),
        ):
            with self.subTest(override=override), self.assertRaisesRegex(ConfigurationError, f"tiktok.*{message}"):
                resolve(video={"config": {
                    "editing": {"shot_duration": {"min_ms": 1000}},
                    "platform": {"targets": ["tiktok"], "overrides": {"tiktok": override}},
                }})
        resolve(video={"config": {"platform": {"overrides": {"tiktok": {"resolution": {"width": 720}}}}}})

    def test_schema_audit_checks_unused_definitions_and_accepts_annotations(self):
        schema = load_json(BUNDLE / "assets" / "config.schema.json")
        schema["$defs"]["unused"] = {"type": "string", "description": "Example", "examples": ["text"]}
        configuration.check_schema(schema)
        for extra in ({"maxLength": 5}, {"allOf": []}, {"$ref": "#/$defs/id", "minLength": 2},
                      {"minimum": 1}, {"$ref": "external.json"}):
            with self.subTest(extra=extra), self.assertRaisesRegex(ConfigurationError, "unused"):
                schema["$defs"]["unused"] = {"type": "string", **extra}
                configuration.check_schema(schema)
        schema["$defs"]["unused"] = {"type": "string", "maxLength": 5}
        configuration._schema.cache_clear()
        try:
            with patch.object(configuration, "load_json", return_value=schema):
                with self.assertRaisesRegex(ConfigurationError, "maxLength"):
                    resolve()
        finally:
            configuration._schema.cache_clear()
        schema["$defs"].pop("unused")
        schema["$defs"]["targetOptions"]["properties"]["new_setting"] = {"type": "string"}
        with self.assertRaisesRegex(ConfigurationError, "platform resolver"):
            configuration.check_schema(schema)

    def test_enriched_presets_have_distinct_editing_and_voice(self):
        presets = [resolve(preset_id=path.stem) for path in (BUNDLE / "assets" / "presets").glob("*.json")]
        for section, field in (("voice", "delivery"), ("editing", "transition"), ("captions", "style")):
            self.assertEqual(len({preset[section][field] for preset in presets}), 7)
        self.assertTrue(all(preset["content"]["hook_preferences"] for preset in presets))

    def test_schema_audit_and_validator_follow_chained_local_references(self):
        assets = BUNDLE / "assets"
        schema = load_json(assets / "config.schema.json")
        schema["$defs"]["baseText"] = schema["$defs"]["text"]
        schema["$defs"]["text"] = {"$ref": "#/$defs/baseText", "description": "Shared text rule"}
        configuration._schema.cache_clear()
        try:
            with patch.object(configuration, "load_json", side_effect=lambda path:
                              schema if path.name == "config.schema.json" else load_json(path)):
                self.assertEqual(resolve()["content"]["niche"], "general")
        finally:
            configuration._schema.cache_clear()

    def test_example_and_platform_cli(self):
        path = BUNDLE / "assets" / "profile-example.json"
        example = load_json(path)
        self.assertEqual(set(example["config"]), set(resolve()))
        base = resolve(channel=example)
        self.assertEqual(base["production"]["budget"]["max_minor_units"], 0)
        result = subprocess.run(
            [sys.executable, str(BUNDLE / "scripts" / "validate.py"), "resolve", "--channel",
             str(path), "--platform", "tiktok"], capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), configuration.resolve_platform(base, "tiktok"))

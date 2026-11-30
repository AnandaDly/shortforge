# Profiles and presets

A channel profile is a reusable JSON document with `schema_version`, `id`, `label`, a partial `config`, and optional `preset_id`. Start with the [channel profile template](../assets/profile-template.json). Keep personal profiles in the working project's `.shortforge/profiles/` or use a file supplied by the creator. A video override has only a `config` object.

Resolve settings from defaults, then the selected style preset, channel profile, and video override in that order. Nested objects merge by field. Scalar values and arrays replace inherited values. An empty list clears an inherited list when the field permits an empty list. Omitted fields and empty objects preserve inherited values, including an inherited `provider_voice`. Required nested members can come from different layers. [Defaults](../assets/defaults.json) · [Comprehensive example](../assets/profile-example.json)

Provisional defaults are 9:16 at 1080 × 1920 and 30 FPS, 150 words per minute, two caption lines, 30 seconds, Blueprint mode, and optional external tools disabled. These settings guide production and can be overridden. Confirm relevant inherited values with the creator. If a change leaves the ratio and resolution inconsistent, set matching dimensions or a matching ratio.

Starter IDs are `cinematic-documentary`, `faceless-horror`, `stickman-explainer`, `motion-graphics`, `gaming-storytelling`, `tech-explainer`, and `3d-character-storytelling`. Use the channel's preset unless the creator requests a different one. A custom preset uses the same envelope without `preset_id`. Supply the custom file explicitly when selecting it. An explicit selection can replace an unavailable channel preset. The presets are editable preferences for framing, lighting, color, camera and rhythm.

Run the [configuration helper](../scripts/validate.py) with Python 3.11+.

```text
python path/to/shortforge/scripts/validate.py profile path/to/channel.json
python path/to/shortforge/scripts/validate.py resolve --channel path/to/channel.json --video path/to/video.json
python path/to/shortforge/scripts/validate.py resolve --preset stickman-explainer
python path/to/shortforge/scripts/validate.py resolve --channel path/to/channel.json --platform tiktok
```

Use `--preset-file path/to/preset.json` for a custom preset. Review any provisional defaults with the creator during intake. A provider preference or budget is planning input.

`--platform` applies the selected target's overrides after base inheritance and validates the result. Select the target in `platform.targets` first. A shot minimum greater than runtime is an error. A maximum greater than runtime produces an advisory because shorter shots can still fit.

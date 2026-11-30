# Profiles and presets

A channel profile is a reusable JSON document with `schema_version`, `id`, `label`, a partial `config`, and optional `preset_id`. Start with the [channel profile template](../assets/profile-template.json). Keep personal profiles in the working project's `.shortforge/profiles/` or use a file supplied by the creator. A video override has only a `config` object.

Resolve settings from [defaults](../assets/defaults.json), then the selected style preset, channel profile, and video override in that order. Nested objects merge by field. Scalar values and arrays replace inherited values. An empty list clears an inherited list when the field permits an empty list. Omitted fields and empty objects leave inherited values intact. Validate partial layers and the final result against the configuration contract. Required nested members may come from different layers.

Starter IDs are `cinematic-documentary`, `faceless-horror`, `stickman-explainer`, `motion-graphics`, `gaming-storytelling`, `tech-explainer`, and `3d-character-storytelling`. Use the channel's preset unless the creator requests a different one. A custom preset uses the same envelope without `preset_id`. Supply the custom file explicitly when selecting it. An explicit selection can replace an unavailable channel preset. The presets are editable preferences for framing, lighting, color, camera and rhythm.

Run the [configuration helper](../scripts/validate.py) with Python 3.11+.

```text
python path/to/shortforge/scripts/validate.py profile path/to/channel.json
python path/to/shortforge/scripts/validate.py resolve --channel path/to/channel.json --video path/to/video.json
python path/to/shortforge/scripts/validate.py resolve --preset stickman-explainer
```

Use `--preset-file path/to/preset.json` for a custom preset. Review any provisional defaults with the creator during intake. A provider preference or budget is planning input.

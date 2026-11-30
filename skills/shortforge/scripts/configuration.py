"""Validate and resolve ShortForge configuration without runtime dependencies."""

from copy import deepcopy
from functools import lru_cache
import json
import math
from pathlib import Path
import re


ASSETS = Path(__file__).resolve().parents[1] / "assets"
SCHEMA_TYPES = {
    "object": (dict,), "array": (list,), "string": (str,),
    "integer": (int,), "number": (int, float), "boolean": (bool,),
}
KEYWORDS = {
    "object": {"properties", "required", "additionalProperties"},
    "array": {"items", "minItems", "uniqueItems"},
    "string": {"minLength", "pattern"},
    "integer": {"minimum", "exclusiveMinimum"},
    "number": {"minimum", "exclusiveMinimum"},
    "boolean": set(),
}
ANNOTATIONS = {"title", "description", "$comment", "examples", "default",
               "deprecated", "readOnly", "writeOnly"}
PLATFORM_FIELDS = {
    "visual": {"aspect_ratio": "aspect_ratio", "resolution": "resolution", "frame_rate": "frame_rate"},
    "editing": {"target_duration_ms": "target_duration_ms"},
    "content": {"cta_style": "cta_style"},
    "captions": {"caption_style": "style"},
}


class ConfigurationError(ValueError):
    """A file or configuration field is invalid."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ConfigurationError(f"duplicate object key {key!r}")
        result[key] = value
    return result


def _reject_constant(value):
    raise ConfigurationError(f"{value} is not a JSON number")


def load_json(path):
    """Read a UTF-8 JSON object and reject ambiguous object keys."""
    path = Path(path)
    try:
        with path.open(encoding="utf-8") as stream:
            value = json.load(stream, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    except (OSError, ValueError, RecursionError) as error:
        raise ConfigurationError(f"{path}: {error}") from error
    if not isinstance(value, dict):
        raise ConfigurationError(f"{path}: expected a JSON object")
    return value


@lru_cache(maxsize=1)
def _schema():
    schema = load_json(ASSETS / "config.schema.json")
    check_schema(schema)
    return schema


def check_schema(schema):
    """Fail on schema constraints this bundle cannot enforce."""
    definitions = schema.get("$defs", {})

    def inspect(rules, path, active_refs):
        if not isinstance(rules, dict):
            raise ConfigurationError(f"{path}: expected an object schema")
        keywords = rules.keys() - ANNOTATIONS
        if path == "schema":
            keywords -= {"$schema", "$defs"}
        if "$ref" in keywords:
            ref = rules["$ref"]
            if not isinstance(ref, str) or not ref.startswith("#/$defs/"):
                raise ConfigurationError(f"{path}: expected a local $defs reference")
            name = ref.removeprefix("#/$defs/")
            if keywords != {"$ref"} or name not in definitions or name in active_refs:
                raise ConfigurationError(f"{path}: unsupported $ref or sibling constraint")
            inspect(definitions[name], f"{path} -> {name}", active_refs | {name})
            return
        kind = rules.get("type")
        if not isinstance(kind, str) or kind not in KEYWORDS:
            raise ConfigurationError(f"{path}: unsupported schema type {kind!r}")
        unsupported = keywords - KEYWORDS[kind] - {"type", "const", "enum"}
        if unsupported:
            raise ConfigurationError(f"{path}: unsupported schema keywords {', '.join(sorted(unsupported))}")
        if "additionalProperties" in rules and type(rules["additionalProperties"]) is not bool:
            raise ConfigurationError(f"{path}: only boolean additionalProperties is supported")
        if kind == "array" and "items" not in rules:
            raise ConfigurationError(f"{path}: expected items schema")
        for name, child in rules.get("properties", {}).items():
            inspect(child, f"{path}.properties.{name}", active_refs)
        if "items" in rules:
            inspect(rules["items"], f"{path}.items", active_refs)

    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        raise ConfigurationError("schema: expected the Draft 2020-12 declaration")
    inspect(schema, "schema", set())
    for name, definition in definitions.items():
        inspect(definition, f"schema.$defs.{name}", {name})
    override_fields = {field for fields in PLATFORM_FIELDS.values() for field in fields}
    if definitions["targetOptions"]["properties"].keys() != override_fields:
        raise ConfigurationError("schema.$defs.targetOptions: fields must match the platform resolver")


def _validate(value, rules, path, *, partial=False):
    """Evaluate the JSON Schema keywords used in the bundled schema."""
    while "$ref" in rules:
        definition = rules["$ref"].removeprefix("#/$defs/")
        rules = _schema()["$defs"][definition]

    kind = rules["type"]
    if type(value) not in SCHEMA_TYPES[kind]:
        raise ConfigurationError(f"{path}: expected {kind}")
    if "const" in rules and value != rules["const"]:
        raise ConfigurationError(f"{path}: expected {rules['const']}, got {value!r}")
    if "enum" in rules and value not in rules["enum"]:
        raise ConfigurationError(f"{path}: expected one of {rules['enum']!r}")

    if kind == "object":
        properties = rules.get("properties", {})
        if not partial:
            for key in rules.get("required", ()):
                if key not in value:
                    raise ConfigurationError(f"{path}.{key}: required field is missing")
        for key, item in value.items():
            if key in properties:
                _validate(item, properties[key], f"{path}.{key}", partial=partial)
            elif rules.get("additionalProperties") is False:
                raise ConfigurationError(f"{path}.{key}: unknown field")
    elif kind == "array":
        if len(value) < rules.get("minItems", 0):
            raise ConfigurationError(f"{path}: expected at least {rules['minItems']} item(s)")
        for index, item in enumerate(value):
            _validate(item, rules["items"], f"{path}[{index}]")
        if rules.get("uniqueItems") and any(item in value[:index] for index, item in enumerate(value)):
            raise ConfigurationError(f"{path}: items must be unique")
    elif kind == "string":
        if len(value) < rules.get("minLength", 0):
            raise ConfigurationError(f"{path}: expected nonempty text")
        if "pattern" in rules and not re.search(rules["pattern"], value):
            raise ConfigurationError(f"{path}: must match {rules['pattern']}")
    elif kind in ("integer", "number"):
        if isinstance(value, float) and not math.isfinite(value):
            raise ConfigurationError(f"{path}: expected a finite number")
        if "minimum" in rules and value < rules["minimum"]:
            raise ConfigurationError(f"{path}: must be at least {rules['minimum']}")
        if "exclusiveMinimum" in rules and value <= rules["exclusiveMinimum"]:
            raise ConfigurationError(f"{path}: must be greater than {rules['exclusiveMinimum']}")


def _validate_config(config, *, partial=False):
    _validate(config, _schema(), "config", partial=partial)
    speaker_ids = [speaker["id"] for speaker in config.get("voice", {}).get("speakers", [])]
    if len(speaker_ids) != len(set(speaker_ids)):
        raise ConfigurationError("config.voice.speakers: IDs must be unique")
    shot_duration = config.get("editing", {}).get("shot_duration", {})
    if {"min_ms", "max_ms"} <= shot_duration.keys() and shot_duration["min_ms"] > shot_duration["max_ms"]:
        raise ConfigurationError("config.editing.shot_duration: min_ms must be at most max_ms")
    if partial:
        return
    visual = config["visual"]
    if "aspect_ratio" in visual and "resolution" in visual:
        ratio_width, ratio_height = map(int, visual["aspect_ratio"].split(":"))
        resolution = visual["resolution"]
        if ratio_width * resolution["height"] != ratio_height * resolution["width"]:
            raise ConfigurationError(
                f"config.visual.aspect_ratio {visual['aspect_ratio']} conflicts with resolution "
                f"{resolution['width']}x{resolution['height']}; set a matching ratio and dimensions"
            )
    if shot_duration.get("min_ms", 0) > config["editing"]["target_duration_ms"]:
        raise ConfigurationError(
            "config.editing.shot_duration.min_ms exceeds target_duration_ms; shorten the minimum shot or extend the video"
        )


def editorial_advisory(config):
    """Report a shot ceiling that is longer than the usable runtime."""
    editing = config["editing"]
    if editing.get("shot_duration", {}).get("max_ms", 0) > editing["target_duration_ms"]:
        return "shot_duration.max_ms exceeds target_duration_ms; keep actual shots within the video runtime"
    return None


def _apply_platform(config, target):
    override = config["platform"].get("overrides", {}).get(target, {})
    overlay = {
        section: {dest: override[source] for source, dest in fields.items() if source in override}
        for section, fields in PLATFORM_FIELDS.items()
    }
    result = merge(config, overlay)
    try:
        _validate_config(result)
    except ConfigurationError as error:
        raise ConfigurationError(f"platform {target}: {error}") from error
    return result


def resolve_platform(config, target):
    """Return an independent effective configuration for one selected target."""
    supported = _schema()["properties"]["platform"]["properties"]["targets"]["items"]["enum"]
    if target not in supported:
        raise ConfigurationError(f"unsupported platform {target!r}; choose from {', '.join(supported)}")
    _validate_config(config)
    if target not in config["platform"]["targets"]:
        raise ConfigurationError(f"platform {target!r} is not selected; add it to platform.targets")
    return _apply_platform(config, target)


def validate_layer(data, kind):
    """Check a preset, channel profile, or video override before merging."""
    if kind not in ("preset", "channel", "video"):
        raise ConfigurationError(f"unknown configuration layer {kind!r}")
    _validate(data, _schema()["$defs"][kind], kind)
    _validate_config(data["config"], partial=True)


def merge(base, override):
    """Merge objects recursively, copying all data and replacing other values."""
    result = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict):
            current = result.get(key)
            nested = merge(current if isinstance(current, dict) else {}, value)
            if nested:
                result[key] = nested
        else:
            result[key] = deepcopy(value)
    return result


def _built_in_preset(preset_id):
    _validate(preset_id, _schema()["$defs"]["id"], "preset_id")
    path = ASSETS / "presets" / f"{preset_id}.json"
    if not path.is_file():
        raise ConfigurationError(f"unknown preset {preset_id!r}; choose a built-in ID or supply a preset file")
    preset = load_json(path)
    validate_layer(preset, "preset")
    if preset["id"] != preset_id:
        raise ConfigurationError(f"{path}: id must match the filename")
    return preset


def resolve(*, preset_id=None, preset=None, channel=None, video=None):
    """Return a complete configuration from defaults, preset, channel, and video."""
    result, _ = resolve_with_layers(preset_id=preset_id, preset=preset, channel=channel, video=video)
    return result


def resolve_with_layers(*, preset_id=None, preset=None, channel=None, video=None):
    """Return the resolved configuration and the exact source records used."""
    if preset_id is not None and preset is not None:
        raise ConfigurationError("select either a built-in preset ID or a preset file")
    if channel is not None:
        validate_layer(channel, "channel")
        if preset_id is None and preset is None:
            preset_id = channel.get("preset_id")
    if preset is not None:
        validate_layer(preset, "preset")
    elif preset_id is not None:
        preset = _built_in_preset(preset_id)
    if video is not None:
        validate_layer(video, "video")

    defaults = load_json(ASSETS / "defaults.json")
    _validate(defaults, _schema()["$defs"]["video"], "defaults")
    result = defaults["config"]
    _validate_config(result)
    for layer in (preset, channel, video):
        if layer is not None:
            result = merge(result, layer["config"])
    _validate_resolved(result)
    return result, {"defaults": defaults, "preset": preset, "channel": channel, "video": video}


def _validate_resolved(config):
    _validate_config(config)
    for target in config["platform"]["targets"]:
        if target in config["platform"].get("overrides", {}):
            _apply_platform(config, target)


def patch_resolved(config, patch):
    """Apply a validated video-shaped patch to an already resolved snapshot."""
    validate_layer(patch, "video")
    updated = merge(config, patch["config"])
    _validate_resolved(updated)
    return updated

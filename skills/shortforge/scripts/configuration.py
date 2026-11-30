"""Validate and resolve ShortForge configuration without runtime dependencies."""

from copy import deepcopy
from functools import lru_cache
import json
import math
from pathlib import Path
import re


ASSETS = Path(__file__).resolve().parents[1] / "assets"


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
    return load_json(ASSETS / "config.schema.json")


def _validate(value, rules, path, *, partial=False):
    """Evaluate the JSON Schema keywords used in the bundled schema."""
    if "$ref" in rules:
        definition = rules["$ref"].removeprefix("#/$defs/")
        rules = _schema()["$defs"][definition]

    kind = rules["type"]
    kinds = {
        "object": (dict,), "array": (list,), "string": (str,),
        "integer": (int,), "number": (int, float), "boolean": (bool,),
    }
    if type(value) not in kinds[kind]:
        raise ConfigurationError(f"{path}: expected {kind}")
    if "const" in rules and value != rules["const"]:
        raise ConfigurationError(f"{path}: expected {rules['const']}, got {value!r}")
    if "enum" in rules and value not in rules["enum"]:
        raise ConfigurationError(f"{path}: expected one of {', '.join(rules['enum'])}")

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
        if rules.get("uniqueItems") and len(value) != len(set(value)):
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
    _validate_config(result)
    return result

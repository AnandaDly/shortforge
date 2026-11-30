"""Structural checks for ShortForge creative deliverables."""

from datetime import date
import re
from urllib.parse import urlsplit

from configuration import resolve_platform


KINDS = {
    "research": "research", "evidence": "research", "script": "script",
    "direction": "direction", "storyboard": "storyboard", "continuity": "storyboard",
    "voice": "storyboard",
}
HOOKS = {"curiosity", "contrarian", "visual", "story-driven", "problem-driven",
         "hypothetical", "challenge", "reveal", "emotional", "demonstration"}
DIMENSIONS = {
    "narrative": {"text", "visual", "audio"}, "composition": {"visual"}, "art_style": {"visual"},
    "palette": {"visual"}, "lighting": {"visual"}, "camera": {"motion"},
    "editing_rhythm": {"motion"}, "captions": {"visual"}, "sound": {"audio"},
    "narration": {"audio"}, "continuity": {"visual"},
}
CONTENT_TYPES = {"factual", "fictional", "hypothetical", "opinion", "mixed"}
CLAIM_STATES = {"verified", "disputed", "unverified", "user_supplied"}
REFERENCE_TYPES = {
    "image": {"visual"}, "screenshot": {"visual"},
    "video": {"visual", "audio", "motion", "text"}, "video_url": {"visual", "audio", "motion", "text"},
    "transcript": {"text"}, "storyboard": {"visual", "text"},
    "channel_asset": {"visual", "audio", "motion", "text"}, "description": {"text"},
}
TARGETS = {"youtube-shorts", "instagram-reels", "tiktok"}


class CreativeError(ValueError):
    """An artifact fails its structural creative contract."""


def _require(condition, message):
    if not condition:
        raise CreativeError(message)


def _object(value, label):
    _require(isinstance(value, dict), f"{label}: expected an object")
    return value


def _text(record, *keys):
    for key in keys:
        value = record.get(key)
        _require(isinstance(value, str) and value.strip(), f"{key}: expected nonempty text")


def _array(record, key):
    value = record.get(key)
    _require(isinstance(value, list), f"{key}: expected an array")
    return value


def _index(record, key, *, id_key="id", minimum=1):
    rows = _array(record, key)
    _require(len(rows) >= minimum, f"{key}: expected at least {minimum} entries")
    indexed = {}
    for row in rows:
        _object(row, key)
        _text(row, id_key)
        identifier = row[id_key]
        _require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", identifier) and identifier not in indexed,
                 f"{key}: invalid or duplicate ID {identifier!r}")
        indexed[identifier] = row
    return indexed


def _choices(value, allowed, label):
    _require(isinstance(value, str) and value in allowed, f"{label}: choose one of {', '.join(sorted(allowed))}")


def _links(values, valid, label):
    _require(all(isinstance(value, str) and value in valid for value in values),
             f"{label}: missing or unknown reference")
    _require(len(values) == len(set(values)), f"{label}: duplicate references")


def _integer(value, label, minimum=0):
    _require(type(value) is int and value >= minimum, f"{label}: expected an integer ≥ {minimum}")
    return value


def _date(value, label):
    try:
        parsed = date.fromisoformat(value)
    except (ValueError, TypeError) as error:
        raise CreativeError(f"{label}: expected an ISO calendar date") from error
    _require(parsed.isoformat() == value, f"{label}: expected YYYY-MM-DD")


def estimate_ms(spoken_units, units_per_minute, pause_ms=0):
    """Estimate speech using an explicitly selected language-appropriate unit and rate."""
    units = _integer(spoken_units, "spoken_units")
    rate = _integer(units_per_minute, "units_per_minute", 1)
    return (units * 60000 + rate - 1) // rate + _integer(pause_ms, "pause_ms")


def _research(doc):
    _choices(doc.get("content_type"), CONTENT_TYPES, "content_type")
    _text(doc, "positioning", "audience_need", "premise", "selection_reason")
    pillars = _array(doc, "pillars")
    _require(pillars and all(isinstance(value, str) and value.strip() for value in pillars),
             "pillars: expected at least one content pillar")
    ideas = _index(doc, "ideas")
    for idea in ideas.values():
        _text(idea, "angle", "audience_fit", "originality", "hook_potential", "visual_potential",
              "evidence_need", "feasibility")
    _text(doc, "selected_idea")
    _require(doc["selected_idea"] in ideas, "selected_idea: unknown idea")


def _evidence(doc):
    sources = _index(doc, "evidence", id_key="evidence_id", minimum=0)
    for source in sources.values():
        _text(source, "source_locator", "title", "finding")
        _date(source.get("accessed_at"), "accessed_at")
    claims = _index(doc, "claims", id_key="claim_id", minimum=0)
    for claim in claims.values():
        _text(claim, "text")
        _choices(claim.get("status"), CLAIM_STATES, "claim status")
        links = _array(claim, "evidence_ids")
        _links(links, sources, "claim evidence_ids")
        _require(claim["status"] != "verified" or links, "verified claim requires accessible evidence")
    return claims


def _variants(doc, label, config=None):
    variants = _object(doc.get("variants", {}), f"{label} variants")
    selected = config["platform"]["targets"] if config else TARGETS
    _links(list(variants), selected, f"{label} variant targets")
    return {None: doc, **variants}


def _timeline(rows):
    end = 0
    for row in rows:
        start = _integer(row.get("start_ms"), "start_ms")
        _require(start == end, "timeline must start at zero and be contiguous")
        end = _integer(row.get("end_ms"), "end_ms", start + 1)
    return end


def _script(doc, inputs, config):
    _text(doc, "language", "structure", "payoff")
    hooks = _index(doc, "hooks")
    seen = set()
    for hook in hooks.values():
        _text(hook, "opening", "promise")
        _choices(hook.get("category"), HOOKS, "hook category")
        opening = " ".join(hook["opening"].lower().split())
        _require(opening not in seen, "hook openings must be distinct")
        seen.add(opening)
    _text(doc, "selected_hook")
    _require(doc["selected_hook"] in hooks, "selected_hook: unknown hook")
    if "research" in inputs:
        _require(doc.get("idea_id") == inputs["research"].get("selected_idea"), "idea_id: use the selected research idea")
    speakers = _index(doc, "speakers", minimum=0)
    for speaker in speakers.values():
        _text(speaker, "role")
    claims = _evidence(inputs["evidence"]) if "evidence" in inputs else {}
    for target, timeline in _variants(doc, "script", config).items():
        _object(timeline, "script timeline")
        if "cta" in timeline:
            _text(timeline, "cta")
        if target:
            _text(timeline, "reason")
            if "selected_hook" in timeline:
                _text(timeline, "selected_hook")
                _require(timeline["selected_hook"] in hooks, "variant selected_hook: unknown hook")
        _require(timeline.get("timing_basis") == "estimated", "script timing_basis must be estimated")
        segments = _index(timeline, "segments")
        end = _timeline(segments.values())
        timing = _object(timeline.get("speech_timing", doc.get("speech_timing")), "speech_timing")
        _choices(timing.get("unit"), {"words", "syllables", "characters"}, "speech timing unit")
        rate = _integer(timing.get("units_per_minute"), "units_per_minute", 1)
        for segment in segments.values():
            _text(segment, "purpose", "visual_intent")
            spoken = segment.get("text")
            _require(isinstance(spoken, str), "segment text: expected spoken text or an empty string")
            units = _integer(segment.get("spoken_units"), "spoken_units")
            pause = _integer(segment.get("pause_ms"), "pause_ms")
            _require(bool(spoken.strip()) == bool(units), "spoken_units must match spoken or silent segment")
            if spoken.strip():
                _links([segment.get("speaker")], speakers, "segment speaker")
                if timing["unit"] == "words":
                    _require(units == len(spoken.split()), "word timing units must match the spoken words")
            else:
                _require(segment.get("speaker") is None, "silent segments cannot have a speaker")
            _require(estimate_ms(units, rate, pause) <= segment["end_ms"] - segment["start_ms"],
                     f"segment {segment['id']} exceeds its estimated timing")
            references = _index(segment, "claims", id_key="claim_id", minimum=0)
            _links(list(references), claims, "script claim")
            for claim_id, usage in references.items():
                _choices(usage.get("framing"), {"asserted", "qualified"}, "claim framing")
                _require(claims[claim_id]["status"] == "verified" or usage["framing"] == "qualified",
                         f"claim {claim_id} must be qualified or removed")
                if usage["framing"] == "qualified":
                    _text(usage, "qualification")
                    _require(usage["qualification"].casefold() in spoken.casefold(),
                             f"claim {claim_id}: qualification must appear in spoken text")
        if config:
            applicable = [target] if target else [None, *[platform for platform in config["platform"]["targets"]
                                                         if platform not in doc.get("variants", {})]]
            for platform in applicable:
                settings = resolve_platform(config, platform) if platform else config
                _require(end <= settings["editing"]["target_duration_ms"],
                         f"{platform or 'base'} script exceeds target duration; add an effective variant where applicable")


def _direction(doc):
    _text(doc, "style_summary", "production_approach")
    references = _index(doc, "references", minimum=0)
    for ref in references.values():
        _text(ref, "locator")
        _choices(ref.get("kind"), REFERENCE_TYPES, "reference kind")
        _choices(ref.get("access"), {"inspected", "partial", "inaccessible"}, "reference access")
        _choices(ref.get("rights"), {"cleared", "restricted", "unknown"}, "reference rights")
        modalities = _array(ref, "modalities")
        allowed = REFERENCE_TYPES[ref["kind"]] if ref["access"] != "inaccessible" else set()
        _links(modalities, allowed, "reference access/modalities")
        if ref["access"] != "inspected":
            _text(ref, "access_note")
    for observation in _array(doc, "observations"):
        _object(observation, "observation")
        _text(observation, "note")
        _choices(observation.get("dimension"), DIMENSIONS, "observation dimension")
        _choices(observation.get("basis"), {"observed", "user_description", "unknown"}, "observation basis")
        if observation["basis"] != "unknown":
            _text(observation, "reference_id", "locator")
            _links([observation["reference_id"]], references, "observation reference")
        if observation["basis"] == "observed":
            ref = references[observation["reference_id"]]
            _require(ref["access"] != "inaccessible" and ref["kind"] != "description",
                     "observed characteristic requires actual access")
            allowed = set(ref["modalities"]) & DIMENSIONS[observation["dimension"]]
            _choices(observation.get("modality"), allowed, "observed modality")
    choices = _object(doc.get("choices"), "original direction choices")
    _require(choices, "at least one original direction choice is required")
    _links(list(choices), DIMENSIONS, "direction dimensions")
    _text(choices, *choices)


def _continuity(doc):
    for entry in _index(doc, "entries").values():
        _choices(entry.get("type"), {"character", "environment", "prop", "style"}, "continuity type")
        _text(entry, "description", "anchor", "restrictions")


def _storyboard(doc, inputs, config):
    _require("script" in inputs, "storyboard requires the exact script input")
    script = inputs["script"]
    variants = _variants(doc, "storyboard", config)
    script_variants = _variants(script, "script")
    _require(set(script_variants) <= set(variants), "storyboard requires scene variants for each script variant")
    continuity = _index(inputs["continuity"], "entries") if "continuity" in inputs else {}
    for target, timeline in variants.items():
        _object(timeline, "storyboard timeline")
        _require(timeline.get("timing_basis") == "estimated", "storyboard timing_basis must be estimated")
        scenes = _index(timeline, "scenes")
        segments = _index(script_variants.get(target, script), "segments")
        _require(_timeline(scenes.values()) == _timeline(segments.values()), "storyboard duration must match the script")
        for scene in scenes.values():
            _text(scene, "purpose", "subject", "action", "environment", "composition", "framing",
                  "lighting", "camera", "movement", "transition", "asset_source")
            segment_ids = _array(scene, "segment_ids")
            _links(segment_ids, segments, "scene segment")
            expected = [key for key, segment in segments.items() if segment["start_ms"] < scene["end_ms"]
                        and scene["start_ms"] < segment["end_ms"]]
            _require(segment_ids == expected, "scene segment IDs must match the overlapped script timing")
            _links(_array(scene, "continuity_ids"), continuity, "scene continuity")
            for key in ("image_prompt", "video_prompt"):
                if key in scene:
                    _text(scene, key)
            if scene["asset_source"] in ("ai-image", "ai-video"):
                _text(scene, "image_prompt" if scene["asset_source"] == "ai-image" else "video_prompt")
        if config and target:
            limit = resolve_platform(config, target)["editing"]["target_duration_ms"]
            _require(max(scene["end_ms"] for scene in scenes.values()) <= limit,
                     f"{target} storyboard exceeds target duration")


def _voice(doc, inputs):
    _require("script" in inputs, "voice requires the exact script input")
    script = inputs["script"]
    speakers = _index(script, "speakers", minimum=0)
    casting = _index(doc, "casting", minimum=0)
    _links(list(casting), speakers, "voice casting")
    for cast in casting.values():
        _text(cast, "qualities", "language_or_accent", "audition", "voice_design")
    _text(doc, "direction", "recording_notes")
    for pronunciation in _array(doc, "pronunciations"):
        _text(_object(pronunciation, "pronunciation"), "term", "guidance")
    variants = _variants(doc, "voice")
    script_variants = _variants(script, "script")
    _require(set(variants) == set(script_variants), "voice variants must match script variants")
    for target, version in variants.items():
        turns = _array(_object(version, "voice variant"), "turns")
        expected = [(segment["id"], segment["speaker"], segment["text"],
                     segment["start_ms"], segment["end_ms"])
                    for segment in script_variants[target]["segments"] if segment["text"].strip()]
        actual = []
        for turn in turns:
            _text(_object(turn, "voice turn"), "segment_id", "speaker", "text", "delivery")
            _links([turn["speaker"]], casting, "voice speaker")
            actual.append((turn["segment_id"], turn["speaker"], turn["text"],
                           _integer(turn.get("start_ms"), "start_ms"), _integer(turn.get("end_ms"), "end_ms")))
        _require(actual == expected, "clean and expressive spoken text, speaker order and timing must match the script")
    provider = _object(doc.get("provider_format"), "provider_format")
    _choices(provider.get("status"), {"not_requested", "unavailable", "verified"}, "provider format status")
    if provider["status"] == "unavailable":
        _text(provider, "reason")
    if provider["status"] == "verified":
        _text(provider, "provider", "model", "interface", "source_url", "derivative")
        source = urlsplit(provider["source_url"])
        _require(source.scheme == "https" and source.hostname, "provider format requires a documentation URL")
        _date(provider.get("verified_at"), "verified_at")


def has_speech(script):
    return any(segment["text"].strip() for timeline in _variants(script, "script").values()
               for segment in timeline["segments"])


def validate_creative(doc, *, inputs=None, config=None):
    """Validate structure and declared relationships. Human review verifies substance."""
    _object(doc, "creative artifact")
    _require(type(doc.get("schema_version")) is int and doc["schema_version"] == 1, "creative schema_version must be 1")
    _choices(doc.get("kind"), KINDS, "creative kind")
    kind = doc["kind"]
    inputs = inputs or {}
    for name, document in inputs.items():
        _object(document, f"{name} input")
        _require(document.get("kind") == name and type(document.get("schema_version")) is int
                 and document["schema_version"] == 1, f"{name} input needs a matching kind and schema_version 1")
    if kind == "script":
        _script(doc, inputs, config)
    elif kind == "storyboard":
        _storyboard(doc, inputs, config)
    elif kind == "voice":
        _voice(doc, inputs)
    else:
        {"research": _research, "evidence": _evidence, "direction": _direction, "continuity": _continuity}[kind](doc)

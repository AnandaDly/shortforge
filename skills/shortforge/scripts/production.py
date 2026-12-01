"""Deterministic checks and caption exports for planned production."""

import re
from pathlib import PurePosixPath
from urllib.parse import urlsplit

from configuration import resolve_platform
from creative import (ASSET_CATEGORIES, _array, _choices, _date, _index, _integer, _links,
                      _object, _require, _text, _timeline, has_speech)


PRODUCTION = {
    "post": ({"script", "storyboard"}, {"audio", "captions", "editing", "platform", "production", "visual"}),
    "package": ({"post"}, {"captions", "editing", "platform", "visual"}),
    "render_qc": ({"package"}, {"platform", "production"}),
}
QC_CATEGORIES = {"editorial", "script-storyboard", "evidence", "continuity", "voice", "assets", "rights",
                 "captions", "timeline", "platform-settings", "publishing", "playback"}
RENDER_CHECKS = {"playback", "sync", "audio"}
QC_STATUS = {"pass", "fail", "pending", "blocked", "not_applicable"}
PLANNING_CHECKS = {"script-storyboard", "captions", "timeline", "platform-settings", "publishing"}
ASSET_TYPES = (ASSET_CATEGORIES - {"mixed"}) | {
    "narration", "dialogue", "music", "ambience", "sfx", "captions", "graphic", "alignment-render",
}
ALIGNMENT_SUFFIXES = {
    "narration": {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".aif", ".aiff", ".wma", ".webm"},
    "alignment-render": {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"},
}
ALIGNMENT_SUFFIXES["dialogue"] = ALIGNMENT_SUFFIXES["narration"]


def _strings(doc, key, *, required=False):
    items = _array(doc, key)
    _require((items or not required) and all(isinstance(item, str) and item.strip() for item in items),
             f"{key}: expected {'a nonempty' if required else 'an'} array of text")
    return items


def _range(row, duration, label):
    start = _integer(row.get("start_ms"), f"{label} start_ms")
    end = _integer(row.get("end_ms"), f"{label} end_ms", start + 1)
    _require(end <= duration, f"{label} exceeds timeline bounds")
    return start, end


def _exact_keys(mapping, expected, label):
    _require(set(mapping) == set(expected), f"{label}: provide exactly {', '.join(sorted(expected))}")


def _version(ref, registered, kind="media"):
    _require(isinstance(ref, str) and registered.get(ref, {}).get("kind") == kind,
             f"{ref!r}: expected an exact registered {kind} dependency")
    return registered[ref]


def platform_settings(config, target):
    """Project publishing settings, independent of current platform policy."""
    effective = resolve_platform(config, target)
    return {
        "aspect_ratio": effective["visual"].get("aspect_ratio"),
        "resolution": effective["visual"].get("resolution"),
        "frame_rate": effective["visual"].get("frame_rate"),
        "target_duration_ms": effective["editing"]["target_duration_ms"],
    }


def _qc(doc, key, required, media=False):
    checks = _index(doc, key)
    _exact_keys(checks, required, key)
    for identifier, check in checks.items():
        _choices(check.get("status"), QC_STATUS, f"{identifier} QC status")
        _choices(check.get("method"), {"structural", "human", "playback"}, "QC method")
        _text(check, "note")
        if check["status"] == "pass" and (media or identifier == "playback"):
            _require(media and check["method"] == "playback", "media QC pass requires actual playback review")
            _text(check, "reviewer", "evidence")
            _date(check.get("observed_at"), "playback observed_at")
        elif check["status"] == "pass":
            if identifier in {"editorial", "evidence", "continuity", "voice", "rights"}:
                _require(check["method"] == "human", f"{identifier} QC pass requires human review")
            if check["method"] in ("human", "playback"):
                _require(check["method"] == "human", "playback passes belong to supplied-render QC")
                _text(check, "reviewer", "evidence")
                _date(check.get("observed_at"), "review observed_at")
    return checks


def _capabilities(post, registered, assets):
    for capability in _index(post, "capabilities", minimum=0).values():
        _text(capability, "operation", "detail")
        _date(capability.get("checked_at"), "capability checked_at")
        _choices(capability.get("origin"), {"host", "user", "manual"}, "capability origin")
        _choices(capability.get("status"), {"available", "unavailable", "succeeded", "failed",
                                             "deferred", "declined", "unauthorized"}, "capability status")
        outputs = _array(capability, "output_versions")
        _links(outputs, registered, "capability outputs")
        _require(bool(outputs) == (capability["status"] == "succeeded"),
                 "succeeded capability needs registered outputs; other states use no outputs")
        _require(type(capability.get("paid")) is bool, "capability paid must be true or false")
        if capability["origin"] == "host" and capability["status"] in ("succeeded", "failed"):
            _text(capability, "provider", "model")
        if capability["paid"] and capability["status"] in ("succeeded", "failed"):
            authorization = _object(capability.get("authorization"), "paid execution authorization")
            _text(authorization, "reviewer", "scope", "cost_limit")
        for output in outputs:
            _version(output, registered)
            _require(any(asset.get("artifact_version") == output for asset in assets.values()),
                     "capability output must appear in the asset inventory")


def _assets(post, scripts, boards, mode, registered, tasks):
    assets = _index(post, "assets")
    for asset in assets.values():
        _text(asset, "role", "source", "requirements")
        _choices(asset.get("category"), ASSET_TYPES, "asset category")
        _choices(asset.get("status"), {"planned", "missing", "available"}, "asset status")
        _choices(asset.get("origin"), {"planned", "imported", "manual", "tool"}, "asset origin")
        _choices(asset.get("rights"), {"cleared", "unknown", "restricted"}, "asset rights")
        if "redistribution" in asset:
            _redistribution(asset)
        uses = _array(asset, "uses")
        _require(uses, "asset needs scene or segment references")
        for use in uses:
            _object(use, "asset use")
            _choices(use.get("target"), boards, "asset target")
            target = use["target"]
            scenes = _array(use, "scene_ids")
            segments = _array(use, "segment_ids")
            _links(scenes, boards[target], "asset scenes")
            _links(segments, scripts[target], "asset segments")
            _require(scenes or segments, "asset use needs a scene or segment")
        if asset["status"] == "available":
            _text(asset, "provenance")
            _require(asset["origin"] != "planned", "available assets need an actual origin")
            media = _version(asset.get("artifact_version"), registered)
            _require(media.get("stage_id") == "post", "production assets must be registered at post")
            if asset["origin"] == "tool":
                _text(asset, "provider", "model")
                _require(any(capability.get("status") == "succeeded"
                             and asset["artifact_version"] in capability.get("output_versions", [])
                             and (asset["provider"], asset["model"]) == (capability.get("provider"), capability.get("model"))
                             for capability in post.get("capabilities", []) if isinstance(capability, dict)),
                         "tool asset needs a succeeded capability with matching output, provider and model")
        else:
            _require("artifact_version" not in asset, "planned or missing assets have no registered output")
        if asset["status"] != "available" or asset["rights"] != "cleared":
            _text(asset, "limitations")
            if mode != "blueprint":
                task = tasks.get(asset.get("task_id"))
                _require(task and task["stage_id"] == "post" and task.get("effective_status") in ("open", "output_invalid", "waived"),
                         "Assisted or Full missing or uncleared assets need an outstanding post manual task")
    return assets


def _redistribution(asset):
    permission = _object(asset["redistribution"], "source-file redistribution")
    _choices(permission.get("status"), {"cleared", "unknown", "restricted"}, "redistribution status")
    _text(permission, "basis")


def _caption_track(track, segments, duration, settings, registered, language, assets, target):
    _object(track, "captions")
    _require(type(track.get("enabled")) is bool and track["enabled"] == settings["enabled"],
             "caption enablement must match effective settings")
    style = {key: value for key, value in settings.items() if key != "enabled"}
    _require(track.get("style") == style, "caption style must match effective settings")
    _choices(track.get("timing_basis"), {"estimated", "measured"}, "caption timing basis")
    if track["timing_basis"] == "measured":
        ref = track.get("alignment_version")
        media = _version(ref, registered)
        suffix = media.get("suffix", PurePosixPath(media.get("relative_path", "")).suffix)
        _require(any(asset.get("artifact_version") == ref and
                     suffix in ALIGNMENT_SUFFIXES.get(asset["category"], ())
                     and any(use["target"] == target for use in asset["uses"])
                     for asset in assets.values()),
                 "measured captions need a registered audio or video source used by this target")
        _text(track, "alignment_source", "timing_limitations")
        _choices(track.get("verification"), {"verified", "pending"}, "measured alignment verification")
        if track["verification"] == "verified" or "verification_evidence" in track:
            evidence = _object(track.get("verification_evidence"), "caption verification evidence")
            _text(evidence, "reviewer", "observations")
            _date(evidence.get("observed_at"), "caption verification observed_at")
            targets = _array(evidence, "targets")
            _links(targets, {use["target"] for asset in assets.values() if asset.get("artifact_version") == ref
                             for use in asset["uses"]}, "caption verification targets")
            _require(evidence.get("source_version") == ref and target in targets,
                     "caption verification must name the same source version and target")
    omissions = _index(track, "omissions", id_key="segment_id", minimum=0)
    for omission in omissions.values():
        _text(omission, "reason")
    _links(list(omissions), segments, "caption omissions")
    cues = _index(track, "cues", minimum=0)
    if not track["enabled"]:
        _require(not cues and not omissions, "disabled captions cannot have cues or omissions")
        return
    spoken = {}
    end = 0
    for cue in cues.values():
        start, next_end = _range(cue, duration, "caption cue")
        _require(start >= end, "caption cues overlap or are out of order")
        end = next_end
        _text(cue, "text", "segment_id")
        _require(not re.search(r"[\x00-\x09\x0b-\x1f]|\n[ \t]*\n|-->", cue["text"]),
                 "caption contains invalid subtitle text")
        _require(len(cue["text"].splitlines()) <= settings.get("max_lines", 2), "caption exceeds maximum lines")
        _links([cue["segment_id"]], segments, "caption segment")
        segment = segments[cue["segment_id"]]
        if track["timing_basis"] == "estimated":
            _require(segment["start_ms"] <= start and end <= segment["end_ms"], "caption exceeds segment bounds")
        _choices(cue.get("kind"), {"speech", "non-speech"}, "caption kind")
        if cue["kind"] == "speech":
            _require(cue.get("speaker") == segment["speaker"] and segment["text"].strip(), "caption speaker mismatch")
            spoken.setdefault(cue["segment_id"], []).append(cue["text"])
        else:
            _text(cue, "reason")
            _require(cue.get("speaker") is None, "non-speech caption cannot name a speaker")
    for identifier, segment in segments.items():
        parts = spoken.get(identifier, [])
        if identifier in omissions:
            _require(not parts and segment["text"].strip(), "caption omission must name uncaptured spoken text")
        else:
            separator = "" if language.lower().split("-")[0] in {"zh", "ja", "th", "lo", "km", "my"} else " "
            _require(separator.join(" ".join(parts).split()) == separator.join(segment["text"].split()),
                     f"captions must preserve approved spoken text for {identifier} or document an omission")


def _timeline_plan(plan, scenes, segments, assets, settings, registered, target, language):
    _require(plan.get("timing_basis") == "estimated", "editing timeline must be labeled estimated")
    duration = _integer(plan.get("duration_ms"), "video duration", 1)
    edits = _index(plan, "edits", id_key="scene_id")
    _require(list(edits) == list(scenes), "editing order must match storyboard scene order")
    _require(duration == _timeline(edits.values()) <= settings["editing"]["target_duration_ms"],
             "editing duration conflicts with timeline or effective settings")
    _text(plan, "pacing", "grade", "mix", "continuity")
    _require(duration == list(scenes.values())[-1]["end_ms"], "editing duration must match storyboard")
    for key, edit in edits.items():
        _require(all(edit[field] == scenes[key][field] for field in ("start_ms", "end_ms")),
                 "editing offsets must match storyboard")
        _text(edit, "purpose", "cut", "motion", "overlay", "effects")
        references = _array(edit, "asset_ids")
        _links(references, assets, "edit assets")
        _require(references and all(any(use["target"] == target and key in use["scene_ids"]
                                        for use in assets[ref]["uses"]) for ref in references),
                 "edit assets must apply to the current scene and target")
        if source := scenes[key].get("asset"):
            expected = ({item["category"] for item in source["requirements"]}
                        if source["category"] == "mixed" else {source["category"]})
            _require(expected <= {assets[ref]["category"] for ref in references},
                     "edit assets must cover the storyboard source categories")
    covered = set()
    for cue in _index(plan, "audio").values():
        start, end = _range(cue, duration, "audio cue")
        _choices(cue.get("track"), {"narration", "dialogue", "music", "ambience", "sfx", "silence"}, "audio track")
        _text(cue, "purpose", "source_requirement", "mix")
        scene_ids, segment_ids = _array(cue, "scene_ids"), _array(cue, "segment_ids")
        _links(scene_ids, scenes, "audio scenes")
        _links(segment_ids, segments, "audio segments")
        anchors = [scenes[key] for key in scene_ids] + [segments[key] for key in segment_ids]
        _require(anchors and all(start < row["end_ms"] and row["start_ms"] < end for row in anchors),
                 "audio cue timing must overlap all linked scenes or segments")
        if cue["track"] == "silence":
            _require(cue.get("asset_id") is None, "intentional silence has no asset")
        else:
            _links([cue.get("asset_id")], assets, "audio asset")
            asset = assets[cue["asset_id"]]
            _require(asset["category"] == cue["track"] and any(use["target"] == target and (
                set(use["scene_ids"]) & set(scene_ids) or set(use["segment_ids"]) & set(segment_ids)
            ) for use in asset["uses"]), "audio asset must match the cue track and a target anchor")
            if cue["track"] in ("narration", "dialogue"):
                covered.update(segment_ids)
    _require(all(key in covered for key, segment in segments.items() if segment["text"].strip()),
             "spoken segments need narration or dialogue cues")
    _caption_track(plan.get("captions"), segments, duration, settings["captions"], registered, language, assets, target)


def _post(doc, inputs, config, registered, tasks):
    script, board = inputs["script"], inputs["storyboard"]
    targets = config["platform"]["targets"]
    assignments = _object(doc.get("targets"), "post targets")
    _exact_keys(assignments, targets, "post platform coverage")
    timelines = _index(doc, "timelines")
    _links(list(set(assignments.values())), timelines, "timeline assignments")
    _require(set(timelines) == set(assignments.values()), "unused edit timeline")
    scripts = {target: _index(script.get("variants", {}).get(target, script), "segments") for target in targets}
    boards = {target: _index(board.get("variants", {}).get(target, board), "scenes") for target in targets}
    mode = config["production"]["mode"]
    assets = _assets(doc, scripts, boards, mode, registered, tasks)
    _capabilities(doc, registered, assets)
    for target, key in assignments.items():
        _timeline_plan(timelines[key], boards[target], scripts[target], assets,
                       resolve_platform(config, target), registered, target, script["language"])
    _strings(doc, "checklist", required=True)
    if mode != "blueprint":
        _text(doc, "editor_handoff")


def _guidance(guidance):
    _object(guidance, "platform guidance")
    _choices(guidance.get("status"), {"verified", "pending"}, "platform guidance status")
    _text(guidance, "note")
    if guidance["status"] == "verified":
        _date(guidance.get("verified_at"), "platform guidance verified_at")
        for url in _strings(guidance, "sources", required=True):
            parsed = urlsplit(url)
            _require(parsed.scheme == "https" and parsed.hostname, "platform guidance needs official HTTPS sources")


def _package(doc, post, config):
    targets = _object(doc.get("targets"), "publishing targets")
    _exact_keys(targets, config["platform"]["targets"], "publishing platform coverage")
    _exact_keys(post["targets"], targets, "post platform coverage")
    assets = _index(post, "assets")
    for target, package in targets.items():
        _object(package, target)
        _text(package, "title", "description", "cta", "cover", "caption_guidance", "rights_note")
        _strings(package, "hashtags")
        _strings(package, "upload_checklist", required=True)
        _strings(package, "manual_steps")
        _require(package.get("timeline_id") == post["targets"][target], "publishing timeline must match post assignment")
        _require(package.get("export_settings") == platform_settings(config, target),
                 "export settings mismatch effective configuration")
        for credit in _index(package, "credits", id_key="asset_id", minimum=0).values():
            _links([credit["asset_id"]], assets, "credit asset")
            _require(credit.get("rights") == assets[credit["asset_id"]]["rights"], "credit rights must match inventory")
            _text(credit, "text")
        credits = {credit["asset_id"] for credit in package["credits"]}
        _require(all(asset["id"] in credits for asset in assets.values()
                     if any(use["target"] == target for use in asset["uses"])),
                 "credits must address every target asset, including pending rights")
        _guidance(package.get("guidance"))
    qc = _qc(doc, "qc", QC_CATEGORIES)
    if qc["rights"]["status"] == "pass":
        _require(all(asset["rights"] == "cleared" for asset in assets.values()), "uncleared assets prevent a rights pass")
    if qc["assets"]["status"] == "pass":
        _require(all(asset["status"] == "available" for asset in assets.values()), "planned assets prevent an asset completeness pass")
    _strings(doc, "limitations")


def render_technical(doc, settings, duration):
    """Compare available observations with the approved cut, preserving their evidence basis."""
    technical = doc.get("technical", {})
    width, height = technical.get("width"), technical.get("height")
    issues = {}
    resolution = settings["resolution"]
    for field in ("width", "height"):
        if field in technical and technical[field] != resolution[field]:
            issues[field] = f"{technical[field]} px observed, {resolution[field]} px planned"
    a, b = map(int, settings["aspect_ratio"].split(":"))
    ratios = []
    if width and height:
        ratios.append((width, height))
    if "aspect_ratio" in technical:
        ratios.append(tuple(map(int, technical["aspect_ratio"].split(":"))))
    for x, y in ratios:
        if abs(x * b - y * a) * 100 > y * a:
            issues["aspect_ratio"] = f"{x}:{y} observed, {a}:{b} planned"
    if "target" in technical and technical["target"] != doc["target"]:
        issues["target"] = f"{technical['target']} observed, {doc['target']} reviewed"
    rate = settings["frame_rate"]
    if "frame_rate" in technical and abs(technical["frame_rate"] - rate) > 0.1 + 1e-9:
        issues["frame_rate"] = f"{technical['frame_rate']} fps observed, {rate} fps planned"
    if duration is not None and "duration_ms" in technical:
        if abs(technical["duration_ms"] - duration) > max(250, 2000 / rate):
            issues["duration_ms"] = f"{technical['duration_ms']} ms observed, {duration} ms cut"
    deviations = {row["id"] for row in doc.get("technical_deviations", [])}
    required = {"width", "height", "frame_rate", "duration_ms"}
    return {
        "method": technical.get("method", "unavailable"), "observations": technical,
        "mismatches": issues, "unresolved": sorted(issues.keys() - deviations),
        "complete": duration is not None and required <= technical.keys() and technical.get("method") == "inspected",
        "accepted_deviations": doc.get("technical_deviations", []),
    }


def _render(doc, inputs, config, registered):
    _require(config["production"]["mode"] == "full", "supplied-render QC is a Full Production preview")
    _choices(doc.get("target"), config["platform"]["targets"], "render target")
    _text(doc, "provenance")
    _choices(doc.get("origin"), {"supplied", "manual"}, "render origin")
    _choices(doc.get("rights"), {"cleared", "unknown", "restricted"}, "render rights")
    if "redistribution" in doc:
        _redistribution(doc)
    _version(doc.get("render_version"), registered, "supplied-render")
    _strings(doc, "observations", required=True)
    if "technical" in doc:
        technical = _object(doc["technical"], "render technical observations")
        _text(technical, "source")
        _choices(technical.get("method"), {"reported", "inspected"}, "render technical method")
        for field in ("duration_ms", "width", "height"):
            if field in technical:
                _integer(technical[field], f"render {field}", 1)
        if "frame_rate" in technical:
            rate = technical["frame_rate"]
            _require(type(rate) in (int, float) and 0 < rate < float("inf"), "render frame_rate must be positive")
        if "aspect_ratio" in technical:
            ratio = technical["aspect_ratio"]
            _require(isinstance(ratio, str) and re.fullmatch(r"[1-9][0-9]{0,8}:[1-9][0-9]{0,8}", ratio),
                     "render aspect_ratio must use positive width:height")
        if "target" in technical:
            _choices(technical["target"], config["platform"]["targets"], "reported or inspected render target")
    _strings(doc, "issues")
    _qc(doc, "checks", RENDER_CHECKS, media=True)
    target = doc["target"]
    duration = None
    if "post" in inputs:
        post = inputs["post"]
        duration = _index(post, "timelines")[post["targets"][target]]["duration_ms"]
    comparison = render_technical(doc, platform_settings(config, target), duration)
    if "technical_deviations" in doc:
        for key, deviation in _index(doc, "technical_deviations", minimum=0).items():
            _require(key != "target" and key in comparison["mismatches"] and comparison["method"] == "inspected",
                     "technical deviations must address inspected mismatches")
            _text(deviation, "reviewer", "reason", "evidence")
            _date(deviation.get("observed_at"), "technical deviation observed_at")
    return comparison


def validate_production(doc, inputs, config, *, registered=None, tasks=None, approving=False):
    """Check declared structure and exact references. Playback claims need human evidence."""
    _object(doc, "production artifact")
    _require(type(doc.get("schema_version")) is int and doc["schema_version"] == 1, "production schema_version must be 1")
    _choices(doc.get("kind"), PRODUCTION, "production kind")
    kind = doc["kind"]
    missing = PRODUCTION[kind][0] - inputs.keys()
    _require(not missing, f"declare exact production dependencies: {', '.join(sorted(missing))}")
    registered = registered or {}
    if kind == "post":
        if has_speech(inputs["script"]):
            _require("voice" in inputs, "spoken post plans require the exact voice package")
        _post(doc, inputs, config, registered, tasks or {})
    elif kind == "package":
        _package(doc, inputs["post"], config)
        if approving:
            _require(not any(check["status"] in ("fail", "blocked") for check in doc["qc"]),
                     "resolve failed or blocked package QC before approval")
            checks = {check["id"]: check for check in doc["qc"]}
            _require(all(checks[key]["status"] == "pass" and checks[key]["method"] == "structural"
                         for key in PLANNING_CHECKS), "complete required structural planning checks before approval")
    else:
        comparison = _render(doc, inputs, config, registered)
        if approving:
            checks = {check["id"]: check["status"] for check in doc["checks"]}
            _require(checks["playback"] == "pass" and all(checks[key] in ("pass", "not_applicable")
                                                         for key in ("sync", "audio")),
                     "render approval needs playback evidence and resolved sync/audio checks")
            _require(doc["rights"] == "cleared" and not doc["issues"], "resolve render rights and outstanding issues")
            _require(not comparison["unresolved"], "unresolved render technical mismatches: " + ", ".join(
                f"{key}: {comparison['mismatches'][key]}" for key in comparison["unresolved"]))
            if "post" in inputs:
                post = inputs["post"]
                plan = _index(post, "timelines")[post["targets"][doc["target"]]]
                _require(not plan["captions"]["cues"] or checks["sync"] == "pass",
                         "planned caption cues require a playback synchronization pass")
                _require(not any(cue["track"] != "silence" for cue in plan["audio"]) or checks["audio"] == "pass",
                         "planned audio requires a playback audio pass")
        return comparison


def caption_text(track, format_name):
    """Render plain captions. WebVTT notes and the package manifest label estimated timing."""
    if format_name not in ("srt", "vtt"):
        raise ValueError("caption format must be srt or vtt")
    blocks = []
    if format_name == "vtt":
        blocks.append("WEBVTT")
        if track["timing_basis"] == "estimated":
            blocks.append("NOTE Estimated timings. Verify against the final audio.")
        else:
            blocks.append(f"NOTE Measured timings. Alignment verification {track['verification']}.")

    def timestamp(ms):
        total_seconds, fraction = divmod(ms, 1000)
        total_minutes, seconds = divmod(total_seconds, 60)
        hours, minutes = divmod(total_minutes, 60)
        separator = "," if format_name == "srt" else "."
        return f"{hours:02}:{minutes:02}:{seconds:02}{separator}{fraction:03}"

    for index, cue in enumerate(track["cues"], 1):
        label = str(index) if format_name == "srt" else cue["id"]
        text = cue["text"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        blocks.append(f"{label}\n{timestamp(cue['start_ms'])} --> {timestamp(cue['end_ms'])}\n{text}")
    return "\n\n".join(blocks) + "\n" if blocks else ""

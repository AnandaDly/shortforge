"""Export approved production views and verify their portable manifest."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil

from configuration import load_json
from creative import KINDS, TARGETS, has_speech, validate_creative
from creative_export import export_creative
from production import caption_text, render_technical, validate_production


FORMAT_VERSION = 2
PORTABLE = re.compile(r"[a-z0-9][a-z0-9@._-]*")
REF = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*@[1-9][0-9]*")
SHA256 = re.compile(r"[0-9a-f]{64}")
PACKAGE_STAGES = ("brief", "research", "script", "direction", "storyboard", "post", "package")


def output_destination(destination, *, protected, workspace=None):
    """Resolve directory aliases without following the new output directory itself."""
    raw = Path(destination)
    if ".." in raw.parts:
        raise ValueError("output path cannot use traversal")
    raw = raw.absolute()
    parent = raw.parent.resolve(strict=True)
    root = parent / raw.name
    ancestors = [ancestor.resolve() for ancestor in raw.parents]
    if any(path.is_relative_to(directory) for path in (raw, root, *ancestors) for directory in protected):
        raise ValueError("choose a fresh output directory outside project state and the installed bundle")
    if workspace in ancestors and not parent.is_relative_to(workspace):
        raise ValueError("output path crosses a directory link outside the workspace")
    return root


def _safe_path(root, relative):
    if not isinstance(relative, str):
        raise ValueError("package inventory requires portable relative paths")
    parts = PurePosixPath(relative)
    if parts.is_absolute() or not parts.parts or parts.as_posix() != relative or any(
        not PORTABLE.fullmatch(part) or part.endswith(".") for part in parts.parts
    ):
        raise ValueError(f"unsafe package path {relative!r}")
    candidate = root.joinpath(*parts.parts)
    if candidate.resolve() != candidate:
        raise ValueError(f"package path crosses a symlink: {relative}")
    return candidate


def _digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _json(value):
    return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def _timing(track):
    result = {"edit": "estimated", "captions": track["timing_basis"] if track["enabled"] else "disabled"}
    if track["timing_basis"] == "measured":
        result["alignment_verification"] = track["verification"]
        result.update({key: track[key] for key in ("alignment_version", "alignment_source", "timing_limitations",
                                                  "verification_evidence") if key in track})
    return result


def _voice_target(voice, target):
    timeline = voice.get("variants", {}).get(target)
    target_key = target if timeline else None
    view = {**voice, "turns": (timeline or voice)["turns"], "variants": {}}
    provider = deepcopy(voice["provider_format"])
    if provider["status"] in ("unavailable", "not_requested"):
        return view, {"status": provider["status"], "missing": []}
    turns = {(turn["segment_id"], turn["speaker"]) for turn in view["turns"]}
    entries = [entry for entry in provider.get("entries", []) if entry["target"] == target_key]
    covered = {(entry["segment_id"], entry["speaker"]) for entry in entries}
    missing = [f"{segment}/{speaker}" for segment, speaker in sorted(turns - covered)]
    status = "partial" if missing or not entries else "complete"
    if voice["schema_version"] == 2 and entries:
        view["provider_format"] = {**provider, "entries": entries}
    else:
        view["provider_format"] = {"status": "unavailable", "reason": "No traceable derivative for this cut."}
    return view, {"status": status, "missing": missing,
                  "synthesis_tested": provider.get("synthesis_tested", False)}


def _post_view(post):
    lines = ["# Post-production plan", "", "Timeline and sound instructions are planned."]
    if post.get("editor_handoff"):
        lines.extend(["", "## Editor handoff", "", post["editor_handoff"]])
    lines.extend(["", "## Asset inventory", ""])
    for asset in post["assets"]:
        lines.append(f"- {asset['id']} · {asset['category']} · {asset['status']} · {asset['rights']} — "
                     f"{asset['requirements']} Source — {asset['source']}"
                     + (f" · {asset['limitations']}" if asset.get("limitations") else ""))
    for plan in post["timelines"]:
        lines.extend(["", f"## {plan['id']} · {plan['duration_ms']} ms estimated", "",
                      f"Pacing — {plan['pacing']}", f"Grade — {plan['grade']}", f"Mix — {plan['mix']}",
                      f"Continuity — {plan['continuity']}", "", "### Edits", ""])
        for edit in plan["edits"]:
            lines.append(f"- {edit['scene_id']} · {edit['start_ms']}–{edit['end_ms']} ms · {edit['purpose']} · "
                         f"{edit['cut']} · {edit['motion']} · {edit['overlay']} · {edit['effects']} · "
                         f"Assets {', '.join(edit['asset_ids'])}")
        lines.extend(["", "### Sound cues", ""])
        for cue in plan["audio"]:
            lines.append(f"- {cue['id']} · {cue['track']} · {cue['start_ms']}–{cue['end_ms']} ms · {cue['purpose']} · "
                         f"{cue['source_requirement']} · {cue['mix']}")
        track = plan["captions"]
        lines.extend(["", "### Captions", "",
                      f"Enabled — {track['enabled']} · Timing — {track['timing_basis']}",
                      "Style — " + ", ".join(f"{field} = {value}" for field, value in track["style"].items())])
        lines.extend(f"- Omission · {row['segment_id']} — {row['reason']}" for row in track["omissions"])
    lines.extend(["", "## Production checklist", "", *[f"- {item}" for item in post["checklist"]]])
    return "\n".join(lines) + "\n"


def _publishing_view(item):
    settings = item["export_settings"]
    lines = [f"# {item['title']}", "", item["description"], "", f"CTA — {item['cta']}",
             " ".join(item["hashtags"]), "", f"Cover — {item['cover']}",
             f"Captions — {item['caption_guidance']}", f"Rights — {item['rights_note']}",
             f"Export — {settings['aspect_ratio']} · {settings['resolution']['width']} × "
             f"{settings['resolution']['height']} · {settings['frame_rate']} fps · "
             f"{settings['target_duration_ms']} ms target",
             f"Platform guidance · {item['guidance']['status']} — {item['guidance']['note']}"]
    if item["guidance"]["status"] == "verified":
        lines.append(f"Checked {item['guidance']['verified_at']}")
        lines.extend(item["guidance"]["sources"])
    lines.extend(["", "## Credits", "",
                  *[f"- {credit['asset_id']} · {credit['rights']} — {credit['text']}" for credit in item["credits"]],
                 "", "## Upload checklist", "", *[f"- {step}" for step in item["upload_checklist"]],
                 "", "## Manual steps", "", *[f"- {step}" for step in item["manual_steps"]]])
    return "\n".join(lines) + "\n"


def _source_records(report, stages):
    reviewed = {ref for stage in stages for ref in report["stages"][stage]["artifact_versions"]}
    return [
        {**{key: row[key] for key in ("ref", "kind", "sha256", "stage_id", "dependencies")},
         "suffix": PurePosixPath(row["relative_path"]).suffix}
        for row in sorted(report["artifacts"], key=lambda item: item["ref"]) if row["ref"] in reviewed
    ]


def _project_metadata(report):
    if not report["creative_contract"] or report["stages"]["package"]["status"] != "approved":
        raise ValueError("package export needs explicit approval of the structured package")
    if any(report["stages"][stage]["status"] != "approved" for stage in PACKAGE_STAGES):
        raise ValueError("package checkpoints must remain approved and current")
    render_status = report["stages"]["render_qc"]["status"]
    stages = PACKAGE_STAGES + (("render_qc",) if render_status == "approved" else ())
    config = report["configuration"]["base"]
    pending_render_refs = set(report["stages"]["render_qc"]["artifact_versions"]) if render_status != "approved" else set()
    return {
        "format_version": FORMAT_VERSION, "project_id": report["project_id"], "mode": config["production"]["mode"],
        "targets": config["platform"]["targets"], "project_revision": report["revision"],
        "snapshot_id": report["snapshot_id"], "configuration": config,
        "source_artifacts": _source_records(report, stages),
        "outstanding_manual_tasks": report["open_manual_tasks"], "render_qc": render_status,
        "waived_manual_tasks": [task for task in report["manual_tasks"] if task["effective_status"] == "waived"],
        "pending_render_inputs": sorted(row["ref"] for row in report["artifacts"]
                                        if row["kind"] == "supplied-render" and row["ref"] in pending_render_refs),
    }


def validate_project_package(project, manifest=None):
    report = project.status(validate=True)
    current = _project_metadata(report)
    if manifest is not None and any(manifest.get(key) != value for key, value in current.items()):
        raise ValueError("manifest does not match the current reviewed project snapshot")
    sources, by_kind, copies = _sources(current)
    _, docs = _project_documents(project, report, sources, by_kind)
    _, summary = _derive(current, docs, sources, copies)
    if manifest is not None and any(manifest.get(key) != value for key, value in summary.items()):
        raise ValueError("manifest delivery data does not match the current reviewed project snapshot")
    return summary["readiness"]


def _sources(metadata):
    sources = metadata["source_artifacts"]
    if not isinstance(sources, list):
        raise ValueError("source_artifacts must be an array")
    by_ref, by_kind, copies = {}, {}, {}
    ids = set()
    allowed_stages = PACKAGE_STAGES + (("render_qc",) if metadata["render_qc"] == "approved" else ())
    expected_stages = {**KINDS, **{kind: kind for kind in ("brief", "post", "package", "render_qc")},
                       "media": "post", "supplied-render": "render_qc"}
    for row in sources:
        fields = {"ref", "kind", "sha256", "stage_id", "dependencies", "suffix"}
        if (not isinstance(row, dict) or set(row) != fields
                or any(not isinstance(row[key], str) for key in fields - {"dependencies"})
                or not REF.fullmatch(row["ref"]) or not SHA256.fullmatch(row["sha256"])
                or not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", row["kind"])
                or not re.fullmatch(r"(?:\.[a-z0-9]{1,12})?", row["suffix"])
                or row["stage_id"] not in allowed_stages
                or row["stage_id"] != expected_stages.get(row["kind"], row["stage_id"])):
            raise ValueError("invalid source artifact record")
        ref, kind = row["ref"], row["kind"]
        if ref in by_ref:
            raise ValueError(f"duplicate source artifact reference: {ref}")
        identifier = ref.split("@")[0]
        if identifier in ids:
            raise ValueError(f"multiple source versions for artifact ID: {identifier}")
        ids.add(identifier)
        by_ref[ref] = row
        if kind == "brief":
            copies[f"creative/brief-{ref}{row['suffix']}"] = ref
        elif kind in {*KINDS, "post", "package", "render_qc"}:
            if kind in by_kind:
                raise ValueError(f"duplicate authoritative source kind: {kind}")
            by_kind[kind] = row
            relative = f"creative/{kind}.json" if kind in KINDS else kind.replace("_", "-") + ".json"
            copies[relative] = ref
    if not any(row["kind"] == "brief" for row in sources) or not {
        "research", "script", "direction", "storyboard", "post", "package"
    } <= by_kind.keys() or ("render_qc" in by_kind) != (metadata["render_qc"] == "approved"):
        raise ValueError("required authoritative source records are missing or inconsistent")
    for ref, row in by_ref.items():
        deps = row["dependencies"]
        if (not isinstance(deps, list) or any(not isinstance(dep, str) or dep not in by_ref for dep in deps)
                or len(deps) != len(set(deps)) or ref in deps):
            raise ValueError(f"invalid source dependencies: {ref}")
        if any(allowed_stages.index(by_ref[dep]["stage_id"]) > allowed_stages.index(row["stage_id"]) for dep in deps):
            raise ValueError(f"source depends on a later checkpoint: {ref}")
    pending = set(by_ref)
    while pending:
        ready = {ref for ref in pending if pending.isdisjoint(by_ref[ref]["dependencies"])}
        if not ready:
            raise ValueError("cyclic source dependencies")
        pending -= ready
    return by_ref, by_kind, copies


def _validate_sources(metadata, docs, by_ref, by_kind):
    config = metadata["configuration"]
    research = docs["research"]
    if research["content_type"] in ("factual", "mixed") and not docs.get("evidence", {}).get("claims"):
        raise ValueError("exported factual project needs a populated evidence ledger")
    if has_speech(docs["script"]) and "voice" not in docs:
        raise ValueError("exported spoken script needs its voice source")
    tasks = {row["task_id"]: row for key in ("outstanding_manual_tasks", "waived_manual_tasks") for row in metadata[key]}
    for kind, doc in docs.items():
        if doc.get("kind") != kind:
            raise ValueError(f"source JSON kind mismatch: {kind}")
        registered = {ref: by_ref[ref] for ref in by_kind[kind]["dependencies"]}
        inputs = {row["kind"]: docs[row["kind"]] for row in registered.values() if row["kind"] in docs}
        if kind in KINDS:
            validate_creative(doc, inputs={key: value for key, value in inputs.items() if key in KINDS}, config=config)
        else:
            if kind == "render_qc":
                inputs["post"] = docs["post"]
            validate_production(doc, inputs, config, registered=registered, tasks=tasks, approving=True)


def _media(docs, sources, copies, tasks):
    inventory = []
    entries = [(asset, "artifact_version") for asset in docs["post"]["assets"]]
    if "render_qc" in docs:
        entries.append(({**docs["render_qc"], "id": "supplied-render"}, "render_version"))
    candidates = []
    for asset, version_field in entries:
        ref = asset.get(version_field)
        permission = asset.get("redistribution", {})
        if not ref:
            reason, action = asset["status"], "Acquire or create this input and confirm its rights."
        elif asset["rights"] != "cleared":
            reason, action = f"video-use rights {asset['rights']}", "Clear video-use rights or replace this input."
        elif permission.get("status") != "cleared":
            reason = f"source-file redistribution {permission.get('status', 'undocumented')}"
            action = "Use an authorized local copy or obtain redistribution permission."
        else:
            reason, action = "redistribution cleared", "Import the included copy in your editor."
        task = tasks.get(asset.get("task_id"))
        if task:
            action = task["next_action"]
        included = reason == "redistribution cleared"
        candidates.append((asset, ref, included, reason, action))
    # If multiple inventory entries reference the same bytes, honor the most restrictive record.
    excluded = {ref for _, ref, included, _, _ in candidates if ref and not included}
    included_media = {}
    for asset, ref, included, reason, action in candidates:
        if included and ref in excluded:
            included = False
            reason = "another use of this version limits redistribution"
            action = "Resolve all rights records for this version or use an authorized local copy."
        row = {"asset_id": asset["id"], "version": ref, "status": "included" if included else "excluded",
               "reason": reason, "next_action": action}
        if included:
            relative = f"media/{ref}{sources[ref]['suffix']}"
            copies[relative] = ref
            included_media[ref] = row["path"] = relative
        inventory.append(row)
    referenced = {row["version"] for row in inventory}
    for ref, source in sources.items():
        if source["kind"] in ("media", "supplied-render") and ref not in referenced:
            inventory.append({"asset_id": ref.split("@")[0], "version": ref, "status": "excluded",
                              "reason": "registered without a production inventory entry",
                              "next_action": "Add the asset and its rights to the approved inventory if needed."})
    return inventory, included_media


def _plan_views(plan, assets):
    edit = [f"# Editing plan · {plan['id']}", "", f"Planned duration — {plan['duration_ms']} ms",
            *[f"- {key.title()} — {plan[key]}" for key in ("pacing", "grade", "continuity")], ""]
    for row in plan["edits"]:
        edit.append(f"- {row['scene_id']} · {row['start_ms']}–{row['end_ms']} ms · "
                    f"{', '.join(row['asset_ids'])} · " + " · ".join(
                        row[key] for key in ("purpose", "cut", "motion", "overlay", "effects")))
    sound = [f"# Sound cue sheet · {plan['id']}", "", plan["mix"], ""]
    for row in plan["audio"]:
        anchors = ", ".join(row["scene_ids"] + row["segment_ids"])
        sound.append(f"- {row['id']} · {row['track']} · {row['start_ms']}–{row['end_ms']} ms · {anchors} · "
                     f"{row.get('asset_id') or 'silence'} · {row['purpose']} · {row['source_requirement']} · {row['mix']}")
    requirements = ["# Target asset requirements", ""]
    for asset, uses in assets:
        links = ", ".join(dict.fromkeys(anchor for use in uses for anchor in use["scene_ids"] + use["segment_ids"]))
        requirements.append(f"- {asset['id']} · {asset['category']} · {asset['status']} · {links} — "
                            f"{asset['requirements']} Source — {asset['source']}")
    return {name: "\n".join(lines) + "\n" for name, lines in
            (("editing.md", edit), ("sound.md", sound), ("assets.md", requirements))}


def _readiness(docs, plans, tasks):
    post, package, render = docs["post"], docs["package"], docs.get("render_qc")
    checks = {row["id"]: row for row in package["qc"]}
    editorial = {"editorial", "continuity"}
    if docs["research"]["content_type"] in ("factual", "mixed"):
        editorial.add("evidence")
    if "voice" in docs:
        editorial.add("voice")
    blocking_work = any(task.get("blocking") and task["effective_status"] in ("open", "output_invalid")
                        for task in tasks)
    result = {
        "planning": "approved", "structure": "checked",
        "editorial": {key: checks[key] for key in ("editorial", "evidence", "continuity", "voice")},
        "pending_checks": sorted(key for key, row in checks.items() if row["status"] == "pending"),
        "targets": {},
    }
    for target, item in package["targets"].items():
        plan = plans[item["timeline_id"]]
        track = plan["captions"]
        assets = [asset for asset in post["assets"] if any(use["target"] == target for use in asset["uses"])]
        inputs_ready = all(asset["status"] == "available" and asset["rights"] == "cleared" for asset in assets)
        reasons = []
        if not inputs_ready or checks["assets"]["status"] != "pass":
            reasons.append("Asset availability or video-use rights await confirmation.")
        if checks["rights"]["status"] != "pass" or not inputs_ready:
            reasons.append("Rights review is outstanding.")
        if blocking_work or item["manual_steps"]:
            reasons.append("Required manual production or review work remains.")
        if item["guidance"]["status"] != "verified":
            reasons.append("Current platform guidance awaits verification.")
        if any(checks[key]["status"] != "pass" for key in editorial):
            reasons.append("Applicable human editorial checks remain outstanding.")
        reviewed = render is not None and render["target"] == target
        if not reviewed:
            reasons.append("Actual playback and audio review are outstanding.")
        comparison = render_technical(render, item["export_settings"], plan["duration_ms"]) if reviewed else None
        ready = bool(comparison and comparison["complete"] and not comparison["unresolved"])
        if not ready:
            reasons.append("Inspected technical observations for the target render are incomplete.")
        render_checks = {row["id"]: row["status"] for row in render["checks"]} if reviewed else {}
        if track["cues"] and (render_checks.get("sync") != "pass" or track["timing_basis"] != "measured"
                              or track.get("verification") != "verified"):
            reasons.append("Confirm final caption synchronization and the delivered subtitle timing.")
        result["targets"][target] = {
            "duration_ms": plan["duration_ms"], "inputs": "available" if inputs_ready else "pending",
            "media_inspection": render_checks or {"playback": "pending", "sync": "pending", "audio": "pending"},
            "render": "reviewed" if ready else "pending", "technical": comparison,
            "publishing": "ready" if not reasons else "pending", "outstanding": reasons,
        }
    return result


def _handoff(metadata, docs, views, readiness, media, tasks, timing):
    post, package = docs["post"], docs["package"]
    lines = [f"# {metadata['project_id']} production handoff", "", docs["research"]["premise"], "",
             f"Mode — {metadata['mode']} · Targets — {', '.join(metadata['targets'])}", "",
             f"Planning {readiness['planning']} · Structure {readiness['structure']}", ""]
    if readiness["pending_checks"]:
        lines.extend(["Pending package checks — " + ", ".join(readiness["pending_checks"]), ""])
    if post.get("editor_handoff"):
        lines.extend([post["editor_handoff"], ""])
    for target in metadata["targets"]:
        item = package["targets"][target]
        state = readiness["targets"][target]
        settings = item["export_settings"]
        resolution = settings["resolution"]
        lines.extend([f"## {target}", "",
                      f"Planned edit — {state['duration_ms'] / 1000:g} s · Inputs {state['inputs']} · "
                      f"Render {state['render']} · Publishing {state['publishing']}", "",
                      f"1. Read the [approved script]({target}/script.md)."])
        if "voice" in docs:
            lines.append(f"   Record from the [clean narration]({target}/voice-clean.txt) with "
                         f"[delivery direction]({target}/voice-expressive.txt).")
        else:
            lines.append("   Follow the shot and sound plan for this silent script.")
        lines.append(f"2. Source the [required assets]({views[target]['assets.md']}) using the "
                     f"[storyboard]({views[target]['storyboard.md']}).")
        prompts = [f"[{kind} prompts]({views[target][kind + '-prompts.txt']})" for kind in ("image", "video")
                   if kind + "-prompts.txt" in views[target]]
        if prompts:
            lines.append("   Use " + " and ".join(prompts) + " for applicable shots.")
        lines.extend([f"3. Set up a {resolution['width']} × {resolution['height']} ({settings['aspect_ratio']}) "
                      f"sequence at {settings['frame_rate']} fps. Import cleared inputs, build the "
                      f"[edit]({views[target]['editing.md']}), then place and mix the "
                      f"[sound cues]({views[target]['sound.md']})."])
        basis = timing[target]["captions"]
        if timing[target]["tracks_exported"]:
            lines.append(f"4. Import the [{basis} SRT]({target}/captions-{basis}.srt) or "
                         f"[WebVTT]({target}/captions-{basis}.vtt). Verify cue text and timing against final audio, "
                         "then apply the planned styling in the editor.")
        else:
            lines.append("4. Follow the target caption plan in [post-production](post.md). No timed track was exported.")
        lines.extend([f"5. Export at the sequence settings. Check playback, mix, synchronization and rights, then "
                      f"follow the [publishing and upload checklist]({target}/publishing.md).", ""])
        lines.extend(f"- {reason}" for reason in state["outstanding"])
        if state["technical"]:
            lines.extend(f"- Technical observation · {key} — {note}"
                         for key, note in state["technical"]["mismatches"].items())
        lines.append("")
    lines.extend(["## Inputs and rights", "",
                  "Inclusion requires recorded permission to redistribute the source file. "
                  "Check the separate video-use rights before editing or uploading.", ""])
    lines.extend(f"- {row['asset_id']} · {row['version'] or 'unregistered'} · {row['status']} · {row['reason']} — "
                 f"{row['next_action']}" + (f" [{row['path']}]({row['path']})" if row.get("path") else "")
                 for row in media)
    lines.extend(["", "## Outstanding manual work", ""])
    lines.extend([f"- {task['task_id']} · {task['effective_status']} — {task['next_action']}" for task in tasks]
                 or ["None recorded in project state."])
    lines.extend(["", "## Final QC", "", "Review [quality checks](qc.md) and the "
                  "[production checklist](post.md) before upload."])
    lines.extend(f"- {limit}" for limit in package["limitations"])
    return "\n".join(lines) + "\n"


def _derive(metadata, docs, sources, copies):
    post, package = docs["post"], docs["package"]
    render = docs.get("render_qc")
    tasks = metadata["outstanding_manual_tasks"] + metadata["waived_manual_tasks"]
    inventory, included_media = _media(docs, sources, copies, {task["task_id"]: task for task in tasks})
    inventory.extend({"asset_id": ref.split("@")[0], "version": ref, "status": "excluded",
                      "reason": "supplied render review is pending",
                      "next_action": "Review the actual render for this target before distributing it."}
                     for ref in metadata["pending_render_inputs"])
    plans = {plan["id"]: plan for plan in post["timelines"]}
    readiness = _readiness(docs, plans, tasks)
    derived = {f"creative/{kind}.md": export_creative(docs[kind]) for kind in KINDS if kind in docs}
    derived["post.md"] = _post_view(post)
    derived["qc.md"] = "# Package quality checks\n\n" + "\n".join(
        f"- {row['id']} · {row['status']} · {row['method']} — {row['note']}" +
        (f" Review — {row['reviewer']} · {row['observed_at']} · {row['evidence']}" if
         row["status"] == "pass" and row["method"] == "human" else "") for row in package["qc"]
    ) + "\n\n## Delivery readiness\n\n" + "\n".join(
        f"- {target} · Planning {readiness['planning']} · Inputs {row['inputs']} · "
        f"Render {row['render']} · Publishing {row['publishing']}\n"
        + "\n".join(f"  - {reason}" for reason in row["outstanding"])
        for target, row in readiness["targets"].items()
    ) + "\n"
    timing, derivatives, views, shared = {}, {}, {}, {}
    for target in metadata["targets"]:
        item = package["targets"][target]
        derived[f"{target}/publishing.json"] = _json(item)
        derived[f"{target}/publishing.md"] = _publishing_view(item)
        plan = plans[item["timeline_id"]]
        track = plan["captions"]
        timing[target] = {**_timing(track), "tracks_exported": bool(track["enabled"] and track["cues"])}
        if timing[target]["tracks_exported"]:
            for suffix in ("srt", "vtt"):
                derived[f"{target}/captions-{track['timing_basis']}.{suffix}"] = caption_text(track, suffix)
        script = docs["script"]
        variant = script.get("variants", {}).get(target, {})
        target_fields = ("segments", "timing_basis", "speech_timing", "selected_hook", "hook_realization",
                         "reason", "runtime_intent", "rhythm_intent", "cta")
        view = {**script, **{key: variant[key] for key in target_fields if key in variant}, "variants": {}}
        if variant and "runtime_intent" not in variant:
            view.pop("runtime_intent", None)
        derived[f"{target}/script.md"] = export_creative(view)
        if "voice" in docs:
            voice, derivatives[target] = _voice_target(docs["voice"], target)
            for format_name in ("clean", "expressive", "voice-design", "audition", "provider"):
                derived[f"{target}/voice-{format_name}.txt"] = export_creative(voice, format_name)
        board = docs["storyboard"]
        board_view = {**board, **board.get("variants", {}).get(target, {}), "variants": {}}
        target_assets = [(asset, [use for use in asset["uses"] if use["target"] == target])
                         for asset in post["assets"]]
        handoff = _plan_views(plan, [(asset, uses) for asset, uses in target_assets if uses])
        handoff["storyboard.md"] = export_creative(board_view)
        for kind in ("image", "video"):
            if any(scene.get(f"{kind}_prompt") for scene in board_view["scenes"]):
                handoff[f"{kind}-prompts.txt"] = export_creative(board_view, f"{kind}-prompts")
        views[target] = {}
        for name, contents in handoff.items():
            relative = shared.setdefault((name, contents), f"{target}/{name}")
            views[target][name] = relative
            derived[relative] = contents
    limitations = list(package["limitations"])
    if any(state["render"] == "pending" for state in readiness["targets"].values()):
        limitations.append("Rendered-video readiness has not been established for every selected target.")
    if any(row["status"] == "excluded" for row in inventory):
        limitations.append("Some inputs are excluded or still needed. See the handoff's inputs and rights section.")
    derived["readme.md"] = _handoff(metadata, docs, views, readiness, inventory, tasks, timing)
    return derived, {
        "limitations": limitations, "timing": timing, "voice_derivatives": derivatives,
        "included_media": included_media, "media_inventory": inventory, "target_views": views,
        "readiness": readiness, "render_target": render["target"] if render else None,
    }


def _project_documents(project, report, sources, by_kind):
    source_paths = {row["ref"]: project._artifact_path(row["relative_path"]) for row in report["artifacts"]
                    if row["ref"] in sources}
    docs = {}
    for kind, row in by_kind.items():
        path = source_paths[row["ref"]]
        payload = path.read_bytes()
        if hashlib.sha256(payload).hexdigest() != row["sha256"]:
            raise ValueError(f"source changed while reading: {row['ref']}")
        docs[kind] = json.loads(payload)
    return source_paths, docs


def export_package(project, destination):
    report = project.status(validate=True)
    metadata = _project_metadata(report)
    sources, by_kind, copies = _sources(metadata)
    source_paths, docs = _project_documents(project, report, sources, by_kind)
    derived, summary = _derive(metadata, docs, sources, copies)
    protected = (project.workspace / ".shortforge", Path(__file__).resolve().parents[1])
    root = output_destination(destination, protected=protected, workspace=project.workspace)
    root.mkdir()
    files = {}
    made_directories = []
    made_files = []

    def output(relative, data=None, *, source=None):
        path = _safe_path(root, relative)
        for parent in reversed(path.parents):
            if parent != root and parent.is_relative_to(root) and not parent.exists():
                parent.mkdir()
                made_directories.append(parent)
        with path.open("xb") as stream:
            made_files.append(path)
            if source:
                with source.open("rb") as original:
                    shutil.copyfileobj(original, stream)
            else:
                stream.write(data.encode("utf-8"))
        digest = _digest(path)
        if source and digest != sources[copies[relative]]["sha256"]:
            raise ValueError(f"source changed during export: {relative}")
        files[relative] = {"sha256": digest, "bytes": path.stat().st_size}

    try:
        for relative, ref in copies.items():
            output(relative, source=source_paths[ref])
        for relative, data in derived.items():
            output(relative, data)
        manifest = {**metadata, **summary, "files": dict(files)}
        output("manifest.json", _json(manifest))
        return manifest
    except Exception:
        for path in reversed(made_files):
            path.unlink(missing_ok=True)
        for folder in reversed(made_directories):
            folder.rmdir()
        root.rmdir()
        raise


def _validate_metadata(manifest):
    config = manifest["configuration"]
    selected = manifest["targets"]
    if (not isinstance(selected, list) or not selected or any(not isinstance(target, str) for target in selected)
            or len(set(selected)) != len(selected) or not set(selected) <= TARGETS
            or selected != config["platform"]["targets"]):
        raise ValueError("manifest platform coverage differs from configuration")
    mode = manifest["mode"]
    status = manifest["render_qc"]
    if (mode != config["production"]["mode"] or mode not in ("blueprint", "assisted", "full")
            or (mode != "full" and status != "inapplicable")
            or (mode == "full" and status not in ("approved", "pending_artifact", "pending_review", "stale",
                                                   "rejected", "changes_requested", "blocked"))):
        raise ValueError("manifest mode or render review status is inconsistent")
    if (not isinstance(manifest["project_id"], str) or not REF.fullmatch(manifest["project_id"] + "@1")
            or any(type(manifest[key]) is not int or manifest[key] < 1 for key in ("project_revision", "snapshot_id"))):
        raise ValueError("invalid project snapshot identifiers")
    task_ids = set()
    previews = manifest["pending_render_inputs"]
    if (not isinstance(previews, list) or any(not isinstance(ref, str) or not REF.fullmatch(ref) for ref in previews)
            or len(previews) != len(set(previews)) or (previews and (mode != "full" or status == "approved"))):
        raise ValueError("invalid pending render inputs")
    for field, statuses in (("outstanding_manual_tasks", ("open", "output_invalid")),
                            ("waived_manual_tasks", ("waived",))):
        if not isinstance(manifest[field], list):
            raise ValueError("manifest tasks must be arrays")
        for task in manifest[field]:
            if (not isinstance(task, dict) or task.get("effective_status") not in statuses
                    or task.get("stage_id") not in (*PACKAGE_STAGES, "render_qc")
                    or any(not isinstance(task.get(key), str) or not task[key].strip()
                           for key in ("task_id", "next_action"))
                    or task["task_id"] in task_ids):
                raise ValueError("invalid or duplicate manifest task")
            task_ids.add(task["task_id"])


def validate_manifest(root):
    """Validate an offline package against the sources and context carried with it."""
    root = Path(root).absolute()
    root = root.parent.resolve(strict=True) / root.name
    manifest = load_json(_safe_path(root, "manifest.json"))
    if type(manifest.get("format_version")) is not int or manifest["format_version"] != FORMAT_VERSION:
        raise ValueError("unsupported package manifest version; regenerate from the approved project")
    try:
        _validate_metadata(manifest)
        sources, by_kind, copies = _sources(manifest)
        files = manifest["files"]
        if not isinstance(files, dict):
            raise ValueError("invalid package inventory")
        for relative, record in files.items():
            path = _safe_path(root, relative)
            if (not isinstance(record, dict) or set(record) != {"bytes", "sha256"}
                    or type(record["bytes"]) is not int or not path.is_file()
                    or path.stat().st_size != record["bytes"] or _digest(path) != record["sha256"]):
                raise ValueError(f"missing or modified package file: {relative}")
        actual = {path.relative_to(root).as_posix() for path in root.rglob("*")
                  if path.is_file() or path.is_symlink()}
        if "manifest.json" in files or actual != files.keys() | {"manifest.json"}:
            raise ValueError("unexpected package files")
        docs = {}
        for relative, ref in copies.items():
            kind = sources[ref]["kind"]
            if files.get(relative, {}).get("sha256") != sources[ref]["sha256"]:
                raise ValueError(f"missing or inconsistent authoritative source: {relative}")
            if kind in by_kind:
                docs[kind] = load_json(_safe_path(root, relative))
        _validate_sources(manifest, docs, sources, by_kind)
        derived, summary = _derive(manifest, docs, sources, copies)
        if files.keys() != copies.keys() | derived.keys():
            raise ValueError("required package file inventory differs from source")
        for relative, ref in copies.items():
            if files[relative]["sha256"] != sources[ref]["sha256"]:
                raise ValueError(f"exported media differs from its registered source hash: {relative}")
        for relative, text in derived.items():
            if files[relative]["sha256"] != hashlib.sha256(text.encode("utf-8")).hexdigest():
                raise ValueError(f"derived export differs from source: {relative}")
        for key, value in summary.items():
            if manifest.get(key) != value:
                raise ValueError(f"manifest {key} differs from authoritative sources")
    except (KeyError, TypeError, AttributeError, OverflowError) as error:
        raise ValueError(f"malformed package records: {error}") from error
    return manifest

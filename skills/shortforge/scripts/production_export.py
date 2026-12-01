"""Export approved production views and verify their portable manifest."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil

from configuration import load_json
from creative import KINDS, TARGETS
from creative_export import export_creative
from production import caption_text


FORMAT_VERSION = 1
PORTABLE = re.compile(r"[a-z0-9][a-z0-9@._-]*")
PACKAGE_STAGES = ("brief", "research", "script", "direction", "storyboard", "post", "package")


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


def export_package(project, destination):
    report = project.status(validate=True)
    if not report["creative_contract"] or report["stages"]["package"]["status"] != "approved":
        raise ValueError("package export needs explicit approval of the structured package")
    stages = PACKAGE_STAGES
    if any(report["stages"][stage]["status"] != "approved" for stage in stages):
        raise ValueError("package export requires all Blueprint checkpoints through package to remain approved")
    qc_ready = report["stages"]["render_qc"]["status"] == "approved"
    if qc_ready:
        stages += ("render_qc",)
    references = {ref for stage in stages for ref in report["stages"][stage]["artifact_versions"]}
    artifacts = {row["ref"]: row for row in report["artifacts"] if row["ref"] in references}
    configuration = report["configuration"]["base"]
    source_paths = {ref: project._artifact_path(row["relative_path"]) for ref, row in artifacts.items()}
    documents, document_refs = {}, {}
    for ref, row in artifacts.items():
        if row["kind"] in {*KINDS, "post", "package", "render_qc"}:
            payload = source_paths[ref].read_bytes()
            if hashlib.sha256(payload).hexdigest() != row["sha256"]:
                raise ValueError(f"source changed during export: {ref}")
            documents[row["kind"]] = json.loads(payload)
            document_refs[row["kind"]] = ref
    post, package = documents["post"], documents["package"]
    targets = configuration["platform"]["targets"]
    mode = configuration["production"]["mode"]
    raw = Path(destination)
    if ".." in raw.parts:
        raise ValueError("output path cannot use traversal")
    root = raw.absolute()
    protected = (project.workspace / ".shortforge", Path(__file__).resolve().parents[1])
    if root.resolve() != root or any(root.is_relative_to(path) for path in protected):
        raise ValueError("choose a fresh output directory outside project state and the installed bundle")
    root.mkdir()
    files = {}
    made_directories = []
    made_files = []

    def output(relative, content=None, *, source=None, expected=None):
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
                stream.write(content.encode("utf-8"))
        digest = _digest(path)
        if expected and digest != expected:
            raise ValueError(f"source changed during export: {relative}")
        files[relative] = {"sha256": digest, "bytes": path.stat().st_size}
        return relative

    try:
        for ref, row in artifacts.items():
            kind = row["kind"]
            if kind == "brief":
                output(f"creative/brief-{ref}{source_paths[ref].suffix}", source=source_paths[ref], expected=row["sha256"])
            elif kind in KINDS:
                output(f"creative/{kind}.json", source=source_paths[ref], expected=row["sha256"])
                output(f"creative/{kind}.md", export_creative(documents[kind]))
        for kind in ("post", "package"):
            ref = document_refs[kind]
            output(f"{kind}.json", source=source_paths[ref], expected=artifacts[ref]["sha256"])
        output("post.md", _post_view(post))
        output("qc.md", "# Package quality checks\n\n" + "\n".join(
            f"- {row['id']} · {row['status']} · {row['method']} — {row['note']}" for row in package["qc"]
        ) + "\n")
        included_media = {}
        for asset in post["assets"]:
            ref = asset.get("artifact_version")
            if ref and asset["rights"] == "cleared" and ref not in included_media:
                included_media[ref] = output(f"media/{ref}{source_paths[ref].suffix}", source=source_paths[ref],
                                             expected=artifacts[ref]["sha256"])
        if qc_ready:
            render = documents["render_qc"]
            ref = render["render_version"]
            review_ref = document_refs["render_qc"]
            output("render-qc.json", source=source_paths[review_ref], expected=artifacts[review_ref]["sha256"])
            included_media[ref] = output(f"media/{ref}{source_paths[ref].suffix}", source=source_paths[ref],
                                         expected=artifacts[ref]["sha256"])
        timing, derivatives = {}, {}
        plans = {timeline["id"]: timeline for timeline in post["timelines"]}
        for target in targets:
            item = package["targets"][target]
            output(f"{target}/publishing.json", _json(item))
            output(f"{target}/publishing.md", _publishing_view(item))
            track = plans[item["timeline_id"]]["captions"]
            timing[target] = _timing(track)
            if track["enabled"] and track["cues"]:
                for suffix in ("srt", "vtt"):
                    output(f"{target}/captions-{track['timing_basis']}.{suffix}", caption_text(track, suffix))
            script = documents["script"]
            variant = script.get("variants", {}).get(target, {})
            target_fields = ("segments", "timing_basis", "speech_timing", "selected_hook", "hook_realization",
                             "reason", "runtime_intent", "rhythm_intent", "cta")
            view = {**script, **{key: variant[key] for key in target_fields if key in variant}, "variants": {}}
            if variant and "runtime_intent" not in variant:
                view.pop("runtime_intent", None)
            output(f"{target}/script.md", export_creative(view))
            if "voice" in documents:
                voice, derivatives[target] = _voice_target(documents["voice"], target)
                for format_name in ("clean", "expressive", "voice-design", "audition", "provider"):
                    output(f"{target}/voice-{format_name}.txt", export_creative(voice, format_name))
        tasks = report["open_manual_tasks"]
        limitations = list(package["limitations"])
        if not qc_ready:
            limitations.append("Rendered-video readiness has not been established.")
        if any(asset["status"] != "available" or asset["rights"] != "cleared" for asset in post["assets"]):
            limitations.append("Some inputs are planned, missing or await rights clearance. See post.md.")
        summary = (f"# {report['project_id']} production handoff\n\nMode — {mode}\n\n"
                   f"Targets — {', '.join(targets)}\n\n"
                   "See post.md, qc.md, the creative folder and each target's publishing guide.\n\n"
                   "## Limitations\n\n" + "\n".join(f"- {text}" for text in limitations)
                   + "\n\n## Outstanding manual work\n\n"
                   + ("\n".join(f"- {task['task_id']} — {task['next_action']}" for task in tasks) if tasks else "None recorded.")
                   + "\n")
        output("readme.md", summary)
        manifest = {
            "format_version": FORMAT_VERSION, "project_id": report["project_id"], "mode": mode, "targets": targets,
            "project_revision": report["revision"], "snapshot_id": report["snapshot_id"],
            "source_artifacts": [{"ref": ref, "kind": row["kind"], "sha256": row["sha256"]}
                                 for ref, row in sorted(artifacts.items())],
            "files": dict(files), "outstanding_manual_tasks": tasks, "limitations": limitations,
            "timing": timing, "voice_derivatives": derivatives, "included_media": included_media,
            "render_qc": report["stages"]["render_qc"]["status"],
            "render_target": documents["render_qc"]["target"] if qc_ready else None,
        }
        output("manifest.json", _json(manifest))
        return manifest
    except Exception:
        for path in reversed(made_files):
            path.unlink(missing_ok=True)
        for folder in reversed(made_directories):
            folder.rmdir()
        root.rmdir()
        raise


def validate_manifest(root):
    root = Path(root).absolute()
    manifest_path = _safe_path(root, "manifest.json")
    manifest = load_json(manifest_path)
    if (type(manifest.get("format_version")) is not int or manifest["format_version"] != FORMAT_VERSION
            or not isinstance(manifest.get("files"), dict)):
        raise ValueError("unsupported package manifest")
    expected = set(manifest["files"])
    if "manifest.json" in expected or not {"readme.md", "post.json", "package.json", "qc.md"} <= expected:
        raise ValueError("package inventory is incomplete")
    for relative, record in manifest["files"].items():
        path = _safe_path(root, relative)
        if (not isinstance(record, dict) or type(record.get("bytes")) is not int or not path.is_file()
                or path.stat().st_size != record["bytes"] or _digest(path) != record.get("sha256")):
            raise ValueError(f"missing or modified package file: {relative}")
    actual = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file() or path.is_symlink()}
    if actual != expected | {"manifest.json"}:
        raise ValueError("unexpected package files")
    post = json.loads(_safe_path(root, "post.json").read_text(encoding="utf-8"))
    package = json.loads(_safe_path(root, "package.json").read_text(encoding="utf-8"))
    selected = manifest["targets"]
    if (not isinstance(selected, list) or not selected or any(not isinstance(target, str) for target in selected)
            or len(set(selected)) != len(selected) or not set(selected) <= TARGETS):
        raise ValueError("invalid selected platforms in package manifest")
    targets = set(selected)
    if targets != set(post["targets"]) or targets != set(package["targets"]) or targets != set(manifest["timing"]):
        raise ValueError("manifest platform coverage differs from approved package views")
    plans = {plan["id"]: plan for plan in post["timelines"]}
    for target in targets:
        item = package["targets"][target]
        required = {f"{target}/{name}" for name in ("publishing.json", "publishing.md", "script.md")}
        track = plans[item["timeline_id"]]["captions"]
        if manifest["timing"][target] != _timing(track):
            raise ValueError(f"manifest timing differs from the caption plan for {target}")
        if track["enabled"] and track["cues"]:
            required.update(f"{target}/captions-{track['timing_basis']}.{suffix}" for suffix in ("srt", "vtt"))
        if not required <= expected or json.loads(
            _safe_path(root, f"{target}/publishing.json").read_text(encoding="utf-8")
        ) != item:
            raise ValueError(f"missing or inconsistent target views for {target}")
        if track["enabled"] and track["cues"]:
            for suffix in ("srt", "vtt"):
                relative = f"{target}/captions-{track['timing_basis']}.{suffix}"
                if _safe_path(root, relative).read_text(encoding="utf-8") != caption_text(track, suffix):
                    raise ValueError(f"caption export differs from source: {relative}")
    sources = {row["ref"]: row["sha256"] for row in manifest["source_artifacts"]}
    for kind, relative in (("post", "post.json"), ("package", "package.json")):
        matches = [row["sha256"] for row in manifest["source_artifacts"] if row["kind"] == kind]
        if matches != [manifest["files"][relative]["sha256"]]:
            raise ValueError(f"{kind} source hash differs from the manifest inventory")
    for ref, relative in manifest["included_media"].items():
        if relative not in expected or sources.get(ref) != manifest["files"][relative]["sha256"]:
            raise ValueError("exported media differs from its registered source hash")
    if manifest["render_qc"] == "approved":
        review = json.loads(_safe_path(root, "render-qc.json").read_text(encoding="utf-8"))
        if review.get("target") not in targets or review["target"] != manifest["render_target"] or (
            review.get("render_version") not in manifest["included_media"]
        ):
            raise ValueError("supplied render manifest scope differs from its review")
    return manifest

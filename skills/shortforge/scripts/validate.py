"""Local ShortForge bundle and configuration checks."""

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import sqlite3
import sys
from urllib.parse import unquote, urlsplit

from configuration import ConfigurationError, editorial_advisory, load_json, resolve, resolve_platform
from creative import CreativeError, timing_advisories, validate_creative
from creative_export import FORMATS, export_creative
from project_state import Project
from production import validate_production
from production_export import PACKAGE_STAGES, validate_manifest


BUNDLE = Path(__file__).resolve().parents[1]
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
LINK = re.compile(r"\]\([ \t]*(?:<([^>\r\n]+)>|([^<)\s]+))")


def validate_skill(bundle):
    """Check the bundle's simple frontmatter format and direct local links."""
    bundle = bundle.resolve()
    lines = (bundle / "SKILL.md").read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ConfigurationError("SKILL.md: expected YAML frontmatter")
    end = lines.index("---", 1)
    fields = {}
    for line in lines[1:end]:
        key, separator, value = line.partition(":")
        if not separator or key in fields or key not in ("name", "description"):
            raise ConfigurationError(f"SKILL.md: unsupported or duplicate metadata line {line!r}")
        fields[key] = value.strip()
    name = fields.get("name", "")
    if not NAME.fullmatch(name) or len(name) > 64 or name != bundle.name:
        raise ConfigurationError("SKILL.md: name must be valid and match its directory")
    if not 1 <= len(fields.get("description", "")) <= 1024:
        raise ConfigurationError("SKILL.md: description must contain 1–1024 characters")
    body = "\n".join(lines[end + 1:])
    if not body.strip() or len(lines) >= 500:
        raise ConfigurationError("SKILL.md: expected instructions and fewer than 500 lines")
    for bracketed, plain in LINK.findall(body):
        target = bracketed or plain
        url = urlsplit(target)
        if url.scheme in ("https", "http") or target.startswith("#"):
            continue
        path = PurePosixPath(unquote(url.path))
        resolved = (bundle / path).resolve()
        if (url.scheme or url.netloc or path.is_absolute() or ".." in path.parts
                or "\\" in str(path) or not resolved.is_relative_to(bundle) or not resolved.is_file()):
            raise ConfigurationError(f"SKILL.md: invalid or missing bundle link {target!r}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    skill = commands.add_parser("skill", help="check SKILL.md and its bundle-relative links")
    skill.add_argument("bundle", type=Path, nargs="?", default=BUNDLE)
    project = commands.add_parser("project", help="check SQLite and registered artifact integrity")
    project.add_argument("--workspace", type=Path, required=True)
    project.add_argument("--project", required=True)
    creative = commands.add_parser("creative", help="check creative JSON and its declared inputs")
    export = commands.add_parser("export", help="derive a readable companion from validated creative JSON")
    production = commands.add_parser("production", help="check planned production JSON before registration")
    for command in (creative, export, production):
        command.add_argument("artifact", type=Path)
        command.add_argument("--input", action="append", type=Path, default=[], help="upstream creative JSON file")
        command.add_argument("--config", type=Path, help="resolved base configuration JSON")
    export.add_argument("--format", choices=FORMATS, default="markdown")
    package = commands.add_parser("package", help="check an approved project package or exported manifest directory")
    package.add_argument("--workspace", type=Path)
    package.add_argument("--project")
    package.add_argument("--manifest", type=Path, help="export directory containing manifest.json")
    profile = commands.add_parser("profile", help="validate a channel profile with its preset and defaults")
    profile.add_argument("channel", type=Path)
    resolved = commands.add_parser("resolve", help="print a validated resolved configuration as JSON")
    resolved.add_argument("--channel", type=Path)
    resolved.add_argument("--video", type=Path)
    resolved.add_argument("--platform", help="inspect effective settings for one selected platform")
    for command in (profile, resolved):
        choices = command.add_mutually_exclusive_group()
        choices.add_argument("--preset", help="built-in preset ID")
        choices.add_argument("--preset-file", type=Path, help="path to a custom preset JSON file")

    args = parser.parse_args(argv)
    try:
        if args.command == "skill":
            validate_skill(args.bundle)
            print("Bundle valid")
            return 0
        if args.command == "project":
            report = Project(args.workspace, args.project).status(validate=True)
            print(json.dumps(report, indent=2, allow_nan=False))
            return int(bool(report["integrity_failures"] or report["missing_dependencies"] or report["production_errors"]))
        if args.command == "package":
            if bool(args.workspace) != bool(args.project) or not (args.workspace or args.manifest):
                raise ValueError("provide --workspace and --project, --manifest, or both")
            manifest = validate_manifest(args.manifest) if args.manifest else None
            if args.workspace:
                report = Project(args.workspace, args.project).status(validate=True)
                stages = PACKAGE_STAGES
                if not report["creative_contract"] or any(
                    report["stages"][stage]["status"] != "approved" for stage in stages
                ):
                    raise ValueError("package checkpoints must be approved and current; inspect project status")
                if manifest:
                    if report["stages"]["render_qc"]["status"] == "approved":
                        stages += ("render_qc",)
                    reviewed = {ref for stage in stages for ref in report["stages"][stage]["artifact_versions"]}
                    current = {row["ref"]: (row["kind"], row["sha256"]) for row in report["artifacts"]
                               if row["ref"] in reviewed}
                    exported = {row["ref"]: (row["kind"], row["sha256"]) for row in manifest["source_artifacts"]}
                    if (manifest["project_id"] != report["project_id"] or manifest["project_revision"] != report["revision"]
                            or manifest["snapshot_id"] != report["snapshot_id"] or exported != current
                            or len(exported) != len(manifest["source_artifacts"])):
                        raise ValueError("manifest does not match the current reviewed project snapshot")
            print("Production package valid")
            return 0
        if args.command in ("creative", "export", "production"):
            inputs = {}
            for path in args.input:
                document = load_json(path)
                kind = document.get("kind")
                if not isinstance(kind, str) or kind in inputs:
                    raise CreativeError("inputs must have distinct creative kind fields")
                inputs[kind] = document
            document = load_json(args.artifact)
            config = load_json(args.config) if args.config else None
            if args.command == "production":
                validate_production(document, inputs, config if config is not None else resolve())
                print("Planned production structure valid")
                return 0
            validate_creative(document, inputs=inputs, config=config)
            if args.command == "export":
                sys.stdout.reconfigure(encoding="utf-8")
                print(export_creative(document, args.format), end="")
            else:
                print("Creative structure valid")
                for warning in timing_advisories(document, config):
                    print(f"ShortForge timing advisory: {warning}", file=sys.stderr)
            return 0
        result = resolve(
            preset_id=args.preset,
            preset=load_json(args.preset_file) if args.preset_file else None,
            channel=load_json(args.channel) if args.channel else None,
            video=load_json(args.video) if args.command == "resolve" and args.video else None,
        )
        target = getattr(args, "platform", None)
        if target is not None:
            result = resolve_platform(result, target)
        advisory = editorial_advisory(result)
        if advisory:
            print(f"ShortForge warning: {advisory}", file=sys.stderr)
        if target is None:
            for platform in result["platform"].get("overrides", {}):
                if platform in result["platform"]["targets"]:
                    platform_advisory = editorial_advisory(resolve_platform(result, platform))
                    if platform_advisory and platform_advisory != advisory:
                        print(f"ShortForge warning ({platform}): {platform_advisory}", file=sys.stderr)
        if args.command == "resolve":
            print(json.dumps(result, indent=2, allow_nan=False))
        else:
            print("Channel profile valid")
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, sqlite3.Error) as error:
        print(f"ShortForge: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

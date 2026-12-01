"""Initialize, review, and resume local ShortForge projects."""

import argparse
import json
from pathlib import Path
import sqlite3
import sys

from project_state import ACTIONS, STAGES, Project
from production_export import export_package


def _layer_arguments(command):
    presets = command.add_mutually_exclusive_group()
    presets.add_argument("--preset", dest="preset_id", help="built-in preset ID")
    presets.add_argument("--preset-file", type=Path, help="custom preset JSON file")
    command.add_argument("--channel", type=Path, help="channel profile JSON file")
    command.add_argument("--video", type=Path, help="video overrides JSON file")


def _confirmation_arguments(command, *, required=True):
    command.add_argument("--reviewer", required=required, help="name or label of the human reviewer")
    command.add_argument("--confirm", action="store_true", help="attest that the named reviewer explicitly agreed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    help_text = {
        "init": "create a workspace project with a resolved configuration",
        "status": "inspect versions, decisions, configuration and integrity",
        "resume": "inspect saved state and identify the next action",
        "record-artifact": "copy a file into immutable artifact storage",
        "decide": "record a human decision for the exact current review set",
        "reconfigure": "resolve a new full configuration from defaults and selected layers",
        "patch-config": "apply a reviewed partial update to the current configuration",
        "manual-task": "record or update manual work",
        "retire-artifact": "retire a current artifact version and keep its history",
        "migrate": "upgrade a schema 1 project to schema 2",
        "export-package": "derive a portable handoff from an approved production package",
        "enable-creative": "adopt the structured creative approval contract on an existing project",
    }
    entries = {name: commands.add_parser(name, help=help, description=help) for name, help in help_text.items()}
    for name, command in entries.items():
        command.add_argument("--workspace", type=Path, required=True, help="existing workspace directory")
        command.add_argument("--project", required=True, help="project ID")
        if name not in ("status", "resume", "export-package"):
            command.add_argument("--expected-revision", required=True, type=int, help="current revision (0 for init)")
    for name in ("init", "reconfigure"):
        _layer_arguments(entries[name])

    entry = entries["record-artifact"]
    entry.add_argument("--artifact", required=True, help="stable logical ID")
    entry.add_argument("--kind", required=True, help="deliverable kind")
    entry.add_argument("--stage", choices=STAGES, required=True)
    entry.add_argument("--source", type=Path, required=True, help="file to copy")
    entry.add_argument("--depends", action="append", default=[], metavar="ID@VERSION")
    entry.add_argument("--domain", action="append", default=[], metavar="DOMAIN@VERSION")

    entry = entries["decide"]
    entry.add_argument("--stage", choices=STAGES, required=True)
    entry.add_argument("--action", choices=ACTIONS, required=True)
    entry.add_argument("--artifact", action="append", required=True, metavar="ID@VERSION")
    entry.add_argument("--scope", help="optional deliverable waived by a skip")
    entry.add_argument("--reason")
    _confirmation_arguments(entry)

    for name in ("reconfigure", "patch-config", "retire-artifact"):
        entries[name].add_argument("--reason", required=True)
        _confirmation_arguments(entries[name])
    entries["patch-config"].add_argument("--patch", type=Path, required=True, help="video-shaped JSON patch")
    entries["retire-artifact"].add_argument("--artifact", required=True, metavar="ID@VERSION")
    entries["export-package"].add_argument("--output", required=True, type=Path, help="fresh destination directory")

    entry = entries["manual-task"]
    entry.add_argument("--task", required=True, help="stable task ID")
    entry.add_argument("--stage", choices=STAGES, required=True)
    entry.add_argument("--capability", required=True)
    entry.add_argument("--reason", required=True)
    entry.add_argument("--next-action", required=True)
    entry.add_argument("--status", choices=("open", "done", "waived"), default="open")
    entry.add_argument("--output", action="append", default=[], metavar="ID@VERSION")
    entry.add_argument("--blocking", action="store_true", default=None, help="block this stage until resolved")
    entry.add_argument("--requires-output", action="store_true", default=None, help="require registered output on completion")
    entry.add_argument("--completion-note", help="record what was completed when no artifact is required")
    _confirmation_arguments(entry, required=False)

    args = parser.parse_args(argv)
    try:
        project = Project(args.workspace, args.project)
        if args.command in ("status", "resume"):
            result = project.status()
        elif args.command == "export-package":
            result = export_package(project, args.output)
        elif args.command == "migrate":
            result = project.migrate(args.expected_revision)
        elif args.command == "enable-creative":
            result = project.enable_creative(args.expected_revision)
        elif args.command in ("init", "reconfigure"):
            layers = {name: getattr(args, name) for name in ("preset_id", "preset_file", "channel", "video")}
            if args.command == "init":
                result = project.initialize(args.expected_revision, **layers)
            else:
                result = project.reconfigure(args.expected_revision, args.reviewer, args.reason,
                                             confirmed=args.confirm, **layers)
        elif args.command == "record-artifact":
            result = project.record(args.expected_revision, args.artifact, args.kind, args.stage,
                                    args.source, args.depends, args.domain)
        elif args.command == "decide":
            result = project.decide(args.expected_revision, args.stage, args.action, args.artifact,
                                    args.reviewer, confirmed=args.confirm, reason=args.reason, scope=args.scope)
        elif args.command == "patch-config":
            result = project.patch_configuration(args.expected_revision, args.reviewer, args.reason,
                                                 args.patch, confirmed=args.confirm)
        elif args.command == "retire-artifact":
            result = project.retire(args.expected_revision, args.artifact, args.reviewer,
                                    args.reason, confirmed=args.confirm)
        else:
            result = project.manual_task(args.expected_revision, args.task, args.stage, args.capability,
                                         args.reason, args.next_action, status=args.status, outputs=args.output,
                                         blocking=args.blocking, requires_output=args.requires_output,
                                         completion_note=args.completion_note, reviewer=args.reviewer,
                                         confirmed=args.confirm)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, OSError, sqlite3.Error, RuntimeError, KeyError, TypeError) as error:
        print(f"ShortForge: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

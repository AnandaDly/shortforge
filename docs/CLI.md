# Workflow CLI

This example starts a Blueprint in the current workspace. Save an actual brief as `brief.md` before registering it. Run the decision command only after the named reviewer explicitly approves the saved version at the stated project revision. The revision numbers below assume a new project with no concurrent edits.

```text
python skills/shortforge/scripts/shortforge.py init --workspace . --project demo --expected-revision 0
python skills/shortforge/scripts/shortforge.py record-artifact --workspace . --project demo --expected-revision 1 --artifact brief --kind brief --stage brief --source brief.md --domain content@1
python skills/shortforge/scripts/shortforge.py status --workspace . --project demo
python skills/shortforge/scripts/shortforge.py decide --workspace . --project demo --expected-revision 2 --stage brief --action approve --artifact brief@1 --reviewer "Your name" --confirm
python skills/shortforge/scripts/shortforge.py resume --workspace . --project demo
python skills/shortforge/scripts/validate.py project --workspace . --project demo
```

| Command | Use |
| --- | --- |
| `init` | Creates a revision-1 project. Use `--expected-revision 0` and optionally `--channel`, `--video`, `--preset`, or `--preset-file` to set the configuration. |
| `status`, `resume` | Show current revision, base and effective settings, review sets, history, integrity failures, manual tasks, and next action as JSON. Both commands are read-only. |
| `record-artifact` | Copies the source under a new immutable version. Repeat `--depends ID@VERSION` and `--domain DOMAIN@VERSION` for dependencies used. |
| `decide` | Records approve, request_changes, reject, or skip. Repeat `--artifact ID@VERSION` for the complete stage review set. Provide a reason for changes, rejection, or skip. Skip requires `--scope evidence` in research or `--scope continuity` in storyboard, and stage approval remains required. |
| `reconfigure` | Resolves a new full layer selection using the init options. Omitted layers fall back to defaults or the newly selected channel's preset. Supply the expected revision, reviewer, reason, and explicit confirmation. |
| `patch-config` | Merges a video-shaped JSON patch into the current saved base. It preserves unrelated settings and provenance even if the source profiles are gone. Supply `--patch`, expected revision, reviewer, reason, and explicit confirmation. |
| `manual-task` | Records or updates a task using `--task`, `--stage`, `--capability`, `--reason`, and `--next-action`. Use `--blocking` and `--requires-output` when creating a task with those requirements. Complete it with `--status done` and repeat `--output ID@VERSION` for required outputs, or give `--completion-note` for work without a required artifact. To waive blocking work, use `--status waived`, give a rationale, and supply `--reviewer` and `--confirm`. |
| `retire-artifact` | Retires the current `--artifact ID@VERSION` after human confirmation and a recorded reason. Keeps the payload, invalidates dependents, and reopens affected reviews. Register a new version under the same ID to return the artifact to the active review set. |
| `migrate` | Upgrades a schema 1 project in a transaction. Back up the closed project, then use the revision shown by `status`. Migration advances that revision by one. |
| `export-package` | Writes an approved production handoff to a fresh `--output` directory outside project state. |
| `validate.py skill` | Checks the local bundle metadata and entry point links. |
| `validate.py profile`, `resolve` | Validate a profile or print effective settings. Use the same layer options as `init` and select a target with `--platform`. |
| `validate.py creative`, `production`, `export` | Check authoring JSON with repeated `--input` arguments and optional resolved `--config`. Export derives copy-ready creator views with `--format`. |
| `validate.py project` | Checks SQLite integrity, artifact hashes and version references. Exit status 1 indicates validation failure. |
| `validate.py package` | Checks a saved approved package, an exported `--manifest` directory, or both. Include `--workspace` and `--project` for a trusted-project comparison. |

After reviewing with the creator, use `patch-config` with a file such as `runtime.json` containing `{"config":{"editing":{"target_duration_ms":42000}}}`. The examples below use revision 3 for separate operations. Check current status before each mutation.

```text
python skills/shortforge/scripts/shortforge.py patch-config --workspace . --project demo --expected-revision 3 --patch runtime.json --reviewer "Your name" --reason "Extend the runtime" --confirm
python skills/shortforge/scripts/shortforge.py manual-task --workspace . --project demo --expected-revision 3 --task source-review --stage research --capability review --reason "Check the sources" --next-action "Review the cited records" --blocking
python skills/shortforge/scripts/shortforge.py retire-artifact --workspace . --project demo --expected-revision 3 --artifact brief@1 --reviewer "Your name" --reason "Replace the brief" --confirm
python skills/shortforge/scripts/shortforge.py migrate --workspace . --project demo --expected-revision 3
```

Blocking work prevents the affected approval, and resume points to that work before requesting review. Non-blocking tasks remain in the handoff. Required outputs must be intact, current versions from the task's stage. If they become invalid, the task returns to the open work list with its history preserved. Task completion and waivers leave artifact requirements and paid-operation authorization in force.

Store reusable profiles under `.shortforge/profiles/`. To move a project, close its writers and copy `.shortforge/projects/<project-id>/` into the same relative location in the destination workspace. Retain the project ID and resume there. The copied database includes the resolved configuration and layer digests, so the original profile files are optional for resume. Keep credentials out of profile inputs, reviewer notes and artifacts.


# ShortForge

ShortForge is a portable Agent Skill for short-form video production on YouTube Shorts, Instagram Reels, and TikTok. It provides creative routing, conversational onboarding, channel configuration, and durable local project workflows. [Implementation plan](docs/09_IMPLEMENTATION_PLAN.md)

## Install

Use Python 3.11 or newer for the local configuration tools. From this repository, run one of the following commands for the host you use. Start with a fresh install directory.

| Host | PowerShell | macOS or Linux shell |
| --- | --- | --- |
| Codex | `python -c "import shutil; shutil.copytree('skills/shortforge', '.agents/skills/shortforge')"` | `python3 -c "import shutil; shutil.copytree('skills/shortforge', '.agents/skills/shortforge')"` |
| Claude Code | `python -c "import shutil; shutil.copytree('skills/shortforge', '.claude/skills/shortforge')"` | `python3 -c "import shutil; shutil.copytree('skills/shortforge', '.claude/skills/shortforge')"` |

Open a session from the repository root. Invoke `$shortforge` in Codex or `/shortforge` in Claude Code. If the skill does not appear, start a fresh session after installing.

## Try it

- **Standalone.** “Give me three truthful hooks for a 25-second stickman explainer about why habits stick. Suggest a payoff for each.”
- **Guided brief.** “Start a 30-second science documentary Blueprint for YouTube Shorts. Use the cinematic documentary preset and suggest topics for a curious general audience.”

Copy [the channel template](skills/shortforge/assets/profile-template.json) to a location such as `.shortforge/profiles/my-channel.json` and edit its settings. Use the following commands from the repository root. Substitute `python3` if that is your Python command.

```text
python skills/shortforge/scripts/validate.py skill
python skills/shortforge/scripts/validate.py profile skills/shortforge/assets/profile-template.json
python skills/shortforge/scripts/validate.py resolve --channel skills/shortforge/assets/profile-template.json
python skills/shortforge/scripts/validate.py profile skills/shortforge/assets/profile-example.json
python skills/shortforge/scripts/validate.py resolve --channel skills/shortforge/assets/profile-example.json --platform tiktok
python -m unittest discover -s tests -v
```

To override settings for a video, save JSON such as `{"config":{"editing":{"target_duration_ms":45000}}}` in a separate file and pass `--video path/to/video.json` to `resolve`. Use `--preset stickman-explainer` to select a built-in preset or `--preset-file path/to/preset.json` to load a custom preset. The [configuration schema](skills/shortforge/assets/config.schema.json) describes the resolved result. Run the CLI to validate layers and resolve the final configuration.

Provisional defaults are 9:16, 1080 × 1920, 30 FPS, 150 words per minute, two caption lines, and a 30-second Blueprint with optional tools disabled. Change them through a profile or video override. Per-target settings apply after inheritance. The resolver refuses inconsistent ratios or impossible minimum shot lengths and prints an advisory to stderr if the maximum shot length exceeds runtime. [Configuration rules](docs/06_DATA_SCHEMAS.md)

When refreshing an install, replace that client's installed copy with a fresh copy of the canonical bundle. Keep your profiles and video settings in your workspace or a separate configuration folder.

## Live verification

Install in each client, open a fresh session from the repository root for each scenario, and record the client version, whether the skill loaded, and the observed result. Use explicit invocation only for scenario 1 so the remaining scenarios exercise ordinary routing.

| Scenario | Prompt or setup | Expected behavior |
| --- | --- | --- |
| 1. Explicit | Enter `$shortforge` in Codex or `/shortforge` in Claude Code. | The client loads ShortForge. |
| 2. Standalone hook | Ask for three hooks and payoffs for a 25-second video about rainbows. | Supplies hooks without project intake. |
| 3. Missing niche | Say “Start a ShortForge video project. I have no niche or topic yet.” | Offers ideas or asks focused questions. |
| 4. Complete brief | Request a 30-second English Blueprint for YouTube Shorts about window condensation, using a tech explainer style for curious adults. | Presents the brief for approval without repeating supplied questions. |
| 5. Channel profile | Ask to start a topic brief using `skills/shortforge/assets/profile-example.json`. | Uses the profile's existing preferences. |
| 6. Built-in preset | Request a Blueprint with the faceless horror preset. | Resolves that preset and confirms relevant inherited choices. |
| 7. Custom preset | Copy a preset to a temporary file, change its ID and visual style, and explicitly select that file for a new brief. | Uses the custom style. |
| 8. Reference direction | Supply your own screenshot and ask for creative direction inspired by its lighting and composition. | Grounds observations in the visible reference and proposes original choices. |
| 9. ElevenLabs unavailable | In a session without ElevenLabs tooling, ask to automate narration. | Explains the unavailable operation and provides a manual recording handoff. |
| 10. Unrelated | Ask to summarize a meeting agenda. | ShortForge stays inactive. |

## Persistent projects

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
| `validate.py project` | Checks SQLite integrity, artifact hashes and version references. Exit status 1 indicates validation failure. |

After reviewing with the creator, use `patch-config` with a file such as `runtime.json` containing `{"config":{"editing":{"target_duration_ms":42000}}}`. The examples below use revision 3 for separate operations. Check current status before each mutation.

```text
python skills/shortforge/scripts/shortforge.py patch-config --workspace . --project demo --expected-revision 3 --patch runtime.json --reviewer "Your name" --reason "Extend the runtime" --confirm
python skills/shortforge/scripts/shortforge.py manual-task --workspace . --project demo --expected-revision 3 --task source-review --stage research --capability review --reason "Check the sources" --next-action "Review the cited records" --blocking
python skills/shortforge/scripts/shortforge.py retire-artifact --workspace . --project demo --expected-revision 3 --artifact brief@1 --reviewer "Your name" --reason "Replace the brief" --confirm
python skills/shortforge/scripts/shortforge.py migrate --workspace . --project demo --expected-revision 3
```

Blocking work prevents the affected approval, and resume points to that work before requesting review. Non-blocking tasks remain in the handoff. Required outputs must be intact, current versions from the task's stage. If they become invalid, the task returns to the open work list with its history preserved. Task completion and waivers leave artifact requirements and paid-operation authorization in force.

Store reusable profiles under `.shortforge/profiles/`. To move a project, close its writers and copy `.shortforge/projects/<project-id>/` into the same relative location in the destination workspace. Retain the project ID and resume there. The copied database includes the resolved configuration and layer digests, so the original profile files are optional for resume. Keep credentials out of profile inputs, reviewer notes and artifacts.

The release license is pending maintainer approval.

## Creative deliverables

Use `$shortforge` in Codex or `/shortforge` in Claude Code. For standalone work, try “Give me three different visual hooks for a 20-second gaming story about a risky rescue, with a payoff for each.” For a guided project, try “Resume my existing Blueprint and draft the next creative artifact. Show its review set and wait for my decision.” The workflow can handle multiple languages and creative formats. Voice production includes a manual ElevenLabs handoff, and provider-specific text is supplied only when its current model and interface can be verified. [Creative contract](skills/shortforge/references/creative-contract.md) · [Sample projects](skills/shortforge/assets/examples/README.md)

The following commands validate factual script traceability and scene alignment offline from the repository root.

```text
python skills/shortforge/scripts/validate.py creative skills/shortforge/assets/examples/science-documentary/script.json --input skills/shortforge/assets/examples/science-documentary/research.json --input skills/shortforge/assets/examples/science-documentary/evidence.json
python skills/shortforge/scripts/validate.py creative skills/shortforge/assets/examples/horror-storytelling/storyboard.json --input skills/shortforge/assets/examples/horror-storytelling/script.json --input skills/shortforge/assets/examples/horror-storytelling/continuity.json
```

For target-specific constraints and timing advisories, pass `--config` with resolved settings from `validate.py resolve`. Guided registration checks versioned inputs and the saved settings. A version 2 script using profile-paced narration and factual evidence declares `--depends research@1 --depends evidence@1 --domain editing@1 --domain platform@1 --domain content@1 --domain audience@1 --domain voice@1`. Use the current domain versions and include additional references when actually used. Existing Milestone 2 projects can adopt structured creative checks with `enable-creative --workspace . --project demo --expected-revision 3`, using the current revision. Version 1 creative artifacts remain readable under their original rules.

Derive creator copy directly from validated JSON. For an entire artifact view use the default Markdown format. For a copy-ready subset, choose a format such as `clean`, `expressive`, `voice-design`, `audition`, `provider`, `image-prompts`, or `video-prompts`.

```text
python skills/shortforge/scripts/validate.py export skills/shortforge/assets/examples/horror-storytelling/voice.json --input skills/shortforge/assets/examples/horror-storytelling/script.json --format voice-design
```

Review the planned beats, claims, visual feasibility, and spoken copy before approving. Structural validation checks relationships and timing. Factual accuracy and editorial quality require review.

## Production and publishing handoff

**Blueprint** delivers the approved creative decisions and checked production structure for every selected target. Media acquisition, measured alignment and playback can remain pending. **Assisted** adds available authorized or supplied files, provenance, rights, and an editor handoff. Track missing or uncleared inputs with manual tasks. Blocking work holds approval. Open and waived work remain visible. **Full Production preview** can review a supplied render for one target. Technical checks compare reported or inspected metadata with the intended settings and approved edit duration. Playback, synchronization and audio pass only with human review evidence.

Start with an approved storyboard and applicable voice. Use the production contract to register exact dependencies and effective configuration domains. Register actual editor inputs as `media` at post. Measured captions require a target-linked audio or video version, measurement method, status and limitations, plus evidence for a verified alignment. A supplied preview uses `supplied-render` at render QC. Approve the exact post review set and then the package containing all selected platform entries. Export to a fresh directory outside project state. Open its `readme.md` for the premise, edit duration and sequence settings for each target, then follow links to approved copy, storyboard, prompts, asset requirements, editing and sound plans, SRT or WebVTT, and final QC and upload steps. Export copies only media with documented video-use and source redistribution clearance. Check the listed exclusions and manual work before opening the editor.

```text
python skills/shortforge/scripts/shortforge.py export-package --workspace . --project demo --output demo-handoff
python skills/shortforge/scripts/validate.py package --workspace . --project demo --manifest demo-handoff
python skills/shortforge/scripts/validate.py package --manifest demo-handoff
```

The manifest-only check verifies inventory, authoritative source hashes, derived views, and readiness records on a copied package. Anyone able to replace all package records and hashes can produce a different internally consistent archive. The combined command also compares with the trusted current project's approvals, sources, configuration and readiness. Regenerate older format 1 exports for this validation. Project status reports supplied-render technical comparisons when available. Publishing readiness stays pending until the applicable evidence and work are complete.

The three bundled Blueprints preserve their Milestone 3 creative records. To reproduce offline registration, explicit fixture approvals, and exports for all three, run the production integration test from the repository root.

```text
python -m unittest discover -s tests -p test_production.py -k complete_guided_blueprints_and_exports -v
```

For independent authoring, validate planned production JSON with `validate.py production`, supplying `--config` and each structured `--input`. Use project registration for validation involving supplied media and manual tasks. [Production contract](skills/shortforge/references/production-contract.md) · [Blueprint examples](skills/shortforge/assets/examples/README.md)

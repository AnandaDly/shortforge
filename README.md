# ShortForge v0.1 Creative Studio

ShortForge helps creators and production collaborators plan short videos for YouTube Shorts, Instagram Reels, and TikTok. Use it in **Codex** or **Claude Code** to explore a niche, draft a single deliverable, or take a video from idea to an approved, portable production handoff.

The skill covers strategy, evidence and research, hooks, scripts, creative direction from references, storyboards, visual prompts, character continuity, voice direction and manual ElevenLabs handoffs, sound, editing, captions, and publishing copy. Python 3.11 or newer runs the local CLI with its standard library. The workflow can plan and validate a Blueprint without provider credentials. The agent host may need its own connection.

## Install and start

1. Run `python --version` on Windows or `python3 --version` on macOS or Linux. Use that command everywhere below.
2. From a ShortForge checkout or extracted distribution ZIP, copy the entire `skills/shortforge` folder and the root `LICENSE` into the target skill directory.

   | Host | Existing project | Personal reuse |
   | --- | --- | --- |
   | Codex | `<project>/.agents/skills/shortforge` | `~/.agents/skills/shortforge` |
   | Claude Code | `<project>/.claude/skills/shortforge` | `~/.claude/skills/shortforge` |

   Run this from the directory containing `LICENSE` and `skills/`. Replace the destination string with the full path from the table. The command refuses an existing destination and omits Python caches.

   ```text
   python -c "import shutil,sys; from pathlib import Path; dest=Path(sys.argv[1]).expanduser(); notice=Path('LICENSE').read_bytes(); shutil.copytree('skills/shortforge', dest, ignore=shutil.ignore_patterns('__pycache__', '*.pyc')); (dest/'LICENSE').write_bytes(notice)" "PATH TO PROJECT/.agents/skills/shortforge"
   ```

3. Validate the copy from the target project directory. In Claude Code substitute `.claude` for `.agents`. For a personal copy, use the full installed path.

   ```text
   python .agents/skills/shortforge/scripts/validate.py skill
   ```

4. Start a fresh session from the project root. Type `$shortforge` in Codex or `/shortforge` in Claude Code. Claude Code may ask you to trust the workspace. Keep one active copy per host for a given workspace. [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills) · [Claude Code skill discovery](https://code.claude.com/docs/en/skills)

**Update or remove.** Close the session and move the installed `shortforge` directory to a backup outside all discovery directories. Install a fresh copy to update, or leave the discovery path empty to remove it. Check both project and personal locations if the old skill still appears. Keep local profiles and saved projects under your workspace's `.shortforge/`; updating the skill does not move those files. Keep the canonical source at `skills/shortforge/`.

## Try it

- **Standalone** · “Give me three distinct hooks and payoffs for a 20-second stickman Short about a note that escapes a desk.” ShortForge should work on the hooks directly.
- **New project** · “Start an English Blueprint about why the sky looks blue for curious general viewers. Use the cinematic documentary preset and target YouTube Shorts and Instagram Reels. Show the brief for approval.” If you have no topic, ask for niche and topic options first.
- **Resume** · “Resume project `sky-demo` in this workspace. Tell me the earliest pending task or decision and show the exact current review set.” Open the workspace that contains the saved project. The agent handles routine registration and validation. You decide what to approve, revise, or skip.

### Profiles and styles

Copy the [channel template](skills/shortforge/assets/profile-template.json) into `.shortforge/profiles/` and tell the agent to reuse it across videos. Set audience, voice, visuals, target platforms and other preferences once. Add video overrides for a single brief.

Built-in presets are cinematic documentary, stickman explainer, motion graphics, tech explainer, gaming storytelling, faceless horror, and 3D character storytelling. A custom preset can be loaded from JSON. Inheritance runs from defaults to preset, channel, video overrides, and effective target settings. [Preset files](skills/shortforge/assets/presets) · [Configuration rules](docs/06_DATA_SCHEMAS.md)

## Modes and packages

| Mode | What v0.1 delivers |
| --- | --- |
| Blueprint | A checked production plan and publishing handoff for each selected target. Asset production, measured alignment, and playback can remain pending. |
| Assisted | The plan, authorized or supplied assets when available, rights and provenance records, and manual tasks for outstanding work. |
| Full Production preview | Limited intake and QC of a supplied render. The creator uses an editor to assemble and render it and records actual playback, audio and sync observations. |

The package starts with a creator readme. It links target-specific scripts, voice copy, storyboard, prompts, edit and sound plans, asset requirements, timed SRT and WebVTT when applicable, publishing copy, and QC. The manifest tracks exact sources, derived files, readiness, and media inclusion. Offline validation checks consistency. Project-backed validation also compares the current approved snapshot. [Production contract](skills/shortforge/references/production-contract.md)

| Example | Planned cuts |
| --- | --- |
| [Science documentary](skills/shortforge/assets/examples/science-documentary/BRIEF.md) | 18.5 s on YouTube Shorts and Instagram Reels |
| [Stickman explainer](skills/shortforge/assets/examples/stickman-explainer/BRIEF.md) | 19.5 s on YouTube Shorts and 12 s on TikTok |
| [Horror storytelling](skills/shortforge/assets/examples/horror-storytelling/BRIEF.md) | 19.5 s on YouTube Shorts |

From a repository checkout, generate a sample project and usable handoff to inspect, using synthetic fixture approvals and no provider calls.

```text
python tools/reproduce_blueprint.py stickman-explainer --output "stickman demo"
python skills/shortforge/scripts/validate.py package --manifest "stickman demo/handoff"
```

Open `stickman demo/handoff/readme.md`. [All example commands and limitations](skills/shortforge/assets/examples/README.md)

## CLI and tests

The [workflow CLI reference](docs/CLI.md) covers starting, inspecting, approving, revising and moving a saved project. Run `shortforge.py --help` or `validate.py --help` in the installed skill's `scripts/` directory for command details. From the checkout root, run:

```text
python -m unittest discover -s tests -v
python skills/shortforge/scripts/validate.py skill
python skills/shortforge/scripts/validate.py profile skills/shortforge/assets/profile-example.json
```

All six hosted CI jobs passed on the reviewed commit `36041ed`, covering Windows, macOS and Ubuntu on Python 3.11 and 3.15. [Hosted CI run](https://github.com/AnandaDly/shortforge/actions/runs/46827201359)

## Release status and contributing

The maintainer selected the [MIT License](LICENSE). The comprehensive skill refinement is approved for acceptance testing at `36041ed`. Live agent checks and actual media verification are pending. Full Production is partial, and estimated subtitle timing needs review in your editor.

[Release notes and distribution](docs/RELEASE.md) · [Verification report](docs/RELEASE_VERIFICATION.md) · [Contribution guide](CONTRIBUTING.md) · [Roadmap](docs/10_ROADMAP.md)

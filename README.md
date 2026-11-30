# ShortForge

ShortForge is a portable Agent Skill for short-form video production on YouTube Shorts, Instagram Reels, and TikTok. Milestone 1 provides creative routing, conversational onboarding, channel profiles, configurable presets, and local validation. See the [implementation plan](docs/09_IMPLEMENTATION_PLAN.md) for the remaining milestones.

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
python -m unittest discover -s tests -v
```

To override settings for a video, save JSON such as `{"config":{"editing":{"target_duration_ms":45000}}}` in a separate file and pass `--video path/to/video.json` to `resolve`. Use `--preset stickman-explainer` to select a built-in preset or `--preset-file path/to/preset.json` to load a custom preset. The [configuration schema](skills/shortforge/assets/config.schema.json) describes the resolved result. Run the CLI to validate layers and resolve the final configuration.

Milestone 1 review is conversational. Persistent approvals, project resume, and guided end-to-end packages land in later milestones. The release license is pending maintainer approval.

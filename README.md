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

Milestone 1 review is conversational. Persistent approvals, project resume, and guided end-to-end packages land in later milestones. The release license is pending maintainer approval.

# Blueprint production examples

These original sample artifacts are for offline structural tests and editorial exercises. The creative records describe planned shots and performances. Each example also contains a complete Blueprint post plan and publishing package with estimated timings. The bundled planning passes and automated gate approvals use synthetic test records. Human editorial QC, media production and actual playback remain separate activities.

| Example | Creative handoff |
| --- | --- |
| Science documentary | Open on a real patch of sky, trace a blue ray through an original diagram, and match back to the same view. Narration timing is estimated at 150 WPM. Two material claims point to a bundled NASA finding. [Research](science-documentary/research.json) · [Evidence](science-documentary/evidence.json) · [Script](science-documentary/script.json) · [Direction](science-documentary/direction.json) · [Storyboard](science-documentary/storyboard.json) · [Voice](science-documentary/voice.json) |
| Stickman explainer | Show one escaping sticky note, introduce a landing tray as a metaphor, and end with one concrete action. The viewer sees the same note move from the problem to the payoff. A 12-second TikTok variant keeps the words and shortens visual holds. The premise is an illustration of a proposed technique. [Research](stickman-explainer/research.json) · [Script](stickman-explainer/script.json) · [Direction](stickman-explainer/direction.json) · [Storyboard](stickman-explainer/storyboard.json) · [Voice](stickman-explainer/voice.json) · [Video settings](stickman-explainer/video.json) |
| Horror storytelling | Establish a closed door and keep the latch shut while a familiar voice moves behind the listener. Use the same corridor, light and prop details. The handoff has clean turns for two speakers, expressive direction, and an unavailable provider-format note. For guided use, ask the creator to confirm the fiction evidence waiver. [Research](horror-storytelling/research.json) · [Script](horror-storytelling/script.json) · [Direction](horror-storytelling/direction.json) · [Storyboard](horror-storytelling/storyboard.json) · [Continuity](horror-storytelling/continuity.json) · [Voice](horror-storytelling/voice.json) |

Each companion is derived from the JSON in its folder. The script includes hook realization and pacing intent, the storyboard lists source requirements and separate still and motion prompts, and the voice handoff includes casting, audition, clean and expressive copy. [Science handoff](science-documentary/HANDOFF.md) · [Stickman handoff](stickman-explainer/HANDOFF.md) · [Horror handoff](horror-storytelling/HANDOFF.md) · [Editorial review](EDITORIAL-REVIEW.md)

| Blueprint | Production and publishing |
| --- | --- |
| Science documentary | Planned footage and editable diagrams, documentary narration and room tone, estimated captions, and distinct YouTube and Instagram handoffs. [Post plan](science-documentary/post.json) · [Publishing](science-documentary/package.json) |
| Stickman explainer | Original vector layers and dry foley, a distinct 12-second TikTok cut and captions alongside the YouTube version. [Post plan](stickman-explainer/post.json) · [Publishing](stickman-explainer/package.json) |
| Horror storytelling | A fictional premise, closed-door continuity, dialogue, a deliberate silence cue and a restrained grade. [Post plan](horror-storytelling/post.json) · [Publishing](horror-storytelling/package.json) |

## Reproduce the examples

Start with the [science brief](science-documentary/BRIEF.md), [stickman brief](stickman-explainer/BRIEF.md), or [horror brief](horror-storytelling/BRIEF.md). Science and stickman use the settings in their `video.json`. Horror uses default settings with a YouTube Shorts target and a 19.5-second planned edit. Each follows brief → research and evidence or a fiction waiver → script → direction → storyboard and applicable voice → post → package.

From a repository checkout, use fresh output directories. Run the same command with any of the three example names.

```text
python tools/reproduce_blueprint.py science-documentary --output "science demo"
python tools/reproduce_blueprint.py stickman-explainer --output "stickman demo"
python tools/reproduce_blueprint.py horror-storytelling --output "horror demo"
python skills/shortforge/scripts/validate.py package --manifest "science demo/handoff"
python skills/shortforge/scripts/validate.py package --workspace "science demo" --project demo --manifest "science demo/handoff"
```

The tool writes the resolved base settings to `resolved.json` and checks the export both offline and against the fixture project. Open `handoff/readme.md` for the production plan and links to estimated SRT and WebVTT tracks and platform publishing guidance. For your own project, approve real inputs through the workflow after review. The fixture approvals are synthetic. Sample timings, account-specific guidance and playback require review before production or upload. [Production contract](../../references/production-contract.md)

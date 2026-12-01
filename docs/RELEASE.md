# Proposed release notes for v0.1.0

ShortForge Creative Studio is a portable Agent Skill for creators making YouTube Shorts, Instagram Reels, and TikTok. This first release proposes a local, resumable workflow for planning videos and handing them to a creator or editor.

- Use focused creative requests or work through a guided Blueprint with explicit review checkpoints, exact revisions and saved channel settings.
- Plan research, hooks, scripts, reference-driven direction, scene continuity, visual prompts, voice performance, sound, edits, subtitles and publishing copy.
- Reuse seven visual presets or provide a custom preset, channel profile and target-specific overrides.
- Export portable target handoffs with authoritative source files, rights-aware media inventory, readiness and manifest validation.
- Use Assisted mode for supplied and authorized assets. A limited Full Production preview reviews a creator-supplied render. Automated synthesis, speech alignment, composition, rendering and publishing remain future work.
- Reproduce the three sample projects offline. Their synthetic approvals establish workflow behavior and their timings are estimates. [Examples](../skills/shortforge/assets/examples/README.md)

## Installation and distribution

Follow the [installation and quick-start guide](../README.md#install-and-start) for a full copy of the canonical bundle into Codex or Claude Code. After maintainer approval, archive the exact reviewed tree. Run this from the repository root and replace `REVIEWED_REF` with the approved commit or tag.

```text
git archive --format=zip --prefix=shortforge/ --output shortforge-v0.1.0.zip REVIEWED_REF:skills/shortforge
```

Extract into a fresh staging directory. Run `python shortforge/scripts/validate.py skill` there and confirm the extracted tree contains `SKILL.md`, `references/`, `scripts/` and `assets/`. Distribute the approved license and required notices with the ZIP, and use the named reviewed ref to reproduce it.

## Release gates

Feature implementation for the defined scope is complete. The proposed version is prepared for independent review. Hosted matrix results, live discovery and workflow evidence on both hosts, cross-agent resume, paired creative evaluation, manual media checks, and license selection remain separate release requirements. See the [verification report](RELEASE_VERIFICATION.md).

**License recommendation.** MIT is a permissive option suited to copying, adapting and redistributing a small skill and its helper scripts while retaining notices. The maintainer must confirm authorship and rights scope, including bundled sample assets, and explicitly approve a license before publication. This draft does not grant a license. [MIT license text](https://spdx.org/licenses/MIT.html)

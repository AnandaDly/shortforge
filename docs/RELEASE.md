# Proposed release notes for v0.1.0

ShortForge Creative Studio is a portable Agent Skill for creators making YouTube Shorts, Instagram Reels, and TikTok. This first release proposes a local, resumable workflow for planning videos and handing them to a creator or editor.

- Use focused creative requests or work through a guided Blueprint with explicit review checkpoints, exact revisions and saved channel settings.
- Plan research, hooks, scripts, reference-driven direction, scene continuity, visual prompts, voice performance, sound, edits, subtitles and publishing copy.
- Reuse seven visual presets or provide a custom preset, channel profile and target-specific overrides.
- Export portable target handoffs with authoritative source files, rights-aware media inventory, readiness and manifest validation.
- Use Assisted mode for supplied and authorized assets. A limited Full Production preview reviews a creator-supplied render. Automated synthesis, speech alignment, composition, rendering and publishing remain future work.
- Reproduce the three sample projects offline. Their synthetic approvals establish workflow behavior and their timings are estimates. [Examples](../skills/shortforge/assets/examples/README.md)

## Installation and distribution

The maintainer selected the [MIT License](../LICENSE). The archive includes the unchanged license with its copyright and permission notices. Run this from the repository root and use the exact reviewed revision for the build.

```text
git -c core.autocrlf=false -c core.eol=lf archive --format=zip --output shortforge-v0.1.0.zip 36041edbe2bbd38298a9bd04220f7574d2de6879 LICENSE skills/shortforge
```

The Git options keep line endings independent of the local checkout setting. Extract into a fresh staging directory. Check that `LICENSE` matches the reviewed revision byte for byte, and that `skills/shortforge/` contains `SKILL.md`, `references/`, `scripts/` and `assets/`. Run `python skills/shortforge/scripts/validate.py skill` from the staging root. Use the [installation guide](../README.md#install-and-start) from that directory to copy the bundle and license together. Keep any notices already bundled within the skill tree.

## Release gates

Feature implementation for the defined scope is complete. Independent source review approved the comprehensive refinement for acceptance testing and all six hosted jobs passed on `36041ed`. Live discovery and workflow evidence on both hosts, cross-agent resume, qualified paired creative evaluation, and manual media checks remain pending. Publication still requires the maintainer's decision. [Verification report](RELEASE_VERIFICATION.md)

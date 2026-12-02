# Skill specification

Ship the canonical bundle at `skills/shortforge/` with frontmatter `name: shortforge` and a concise description that identifies short-form video planning and production requests. Maintain normal discovery and explicit invocation. Keep the body below 500 lines and make it materially shorter through direct, skill-relative links. Use portable metadata and avoid host-specific permission directives in the shared entry point. [Agent Skills specification](https://agentskills.io/specification)

Copy the complete bundle into `.agents/skills/shortforge/` for Codex or `.claude/skills/shortforge/` for Claude Code. Document explicit invocation as `$shortforge` in Codex and `/shortforge` in Claude Code. Verify both contexts through client smoke tests. [Codex skills](https://learn.chatgpt.com/docs/build-skills) · [Claude Code skills](https://code.claude.com/docs/en/skills)

## Entry point and routing

The entry point resolves bundle resources from the discovered `SKILL.md` directory. The creator's workspace is the location for project data. If a read fails, disclose the actual limitation and give the useful partial or manual handoff that the available inputs support.

Route quick standalone and focused multi-deliverable requests to the relevant stage guides. A focused request can return coordinated prose or tables. Route a new guided project, saved revision, resume, or project handoff through workflow and the current or affected stages. For a standalone handoff or revision, work directly from the supplied inputs. The intent selected here does not change the existing production modes. Use the CLI for durable approvals and state changes.

The nine primary reference modules remain the entry points. Read profiles for settings and the creative or production contract for the structured record in scope. Open examples only for a concrete creative or implementation question. Consult command help for the operation being run. The optional storytelling playbook is linked from the script guide for harder arc, reveal, pacing, and compression decisions. This keeps a quick hook request on the shorter script guide.

| Reference | Load when working on |
|---|---|
| `workflow.md` | Projects, mode selection, approvals, skips, revision, resume, and manual fallbacks |
| `profiles.md` | Content and channel configuration, visual presets and overrides |
| `research.md` | Content strategy, ideation, research and claim-level fact-checking |
| `script.md` | Hooks, storytelling, scriptwriting, segment timing and spoken copy |
| `creative-direction.md` | Reference access and observations, style extraction and original visual and audio direction |
| `storyboard.md` | Shot design and timing, image and video prompts, and character continuity |
| `voice.md` | Casting, delivery, pronunciation, speaker turns and manual ElevenLabs output |
| `post-production.md` | Sound design, captions, editing, asset inventory and QC |
| `publishing.md` | Target-specific packaging and upload handoff |

## Output conventions

- Start strategy with a target audience, viewing promise and platform goals. Rank ideas by fit, evidence needs and production feasibility. Offer meaningful hook alternatives and carry the selected hook into the timed script.
- Anchor shots, prompt bundles, speaker turns, captions and sound cues to stable segment or scene IDs. Define recurring character traits, wardrobe and approved visual anchors where continuity matters. Give video prompts a subject, action, composition, camera motion and intended duration. Image prompts specify a frame and its intended use.
- Maintain a clean script for spoken content and derive caption text and annotated delivery materials as separate artifacts. Apply [voice requirements](07_PROVIDER_ARCHITECTURE.md) when a provider-specific version is requested.
- Route configuration and state checks through local scripts. Treat references as guidance and generated project records as data. Keep market- or provider-specific rules in the relevant reference with dated official sources.

## Creative intelligence

Choose hooks for the specific audience, subject, and intended payoff. Consider curiosity, contrarian, story-driven, visual, problem-driven, hypothetical, challenge, and reveal hooks. Build a curiosity gap or open loop only when the video can answer it. Make the opening promise specific and truthful, and support factual or comparative claims with evidence.

Use setup–twist–payoff, problem–solution, or what-if structures when they serve the premise. Escalate stakes or understanding through the middle, use emotional arcs or purposeful pattern interrupts where they help, and let visuals carry information the narration can leave implicit. Adjust information density to audience knowledge and runtime. Use a seamless loop where the ending can return naturally to the opening while still delivering the payoff. Select techniques for the video rather than requiring a fixed recipe. [Editorial evaluation](08_TESTING_STRATEGY.md)

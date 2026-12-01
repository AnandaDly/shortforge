# Product requirements

The target user is a creator or production collaborator who wants a repeatable, customizable process for vertical short-form video. [Product vision](01_PRODUCT_VISION.md)

## Production modes

| Mode | Product definition | v0.1 delivery |
|---|---|---|
| Blueprint | Generate a complete production blueprint without requiring a media-generation API. | Approved planning package covering research or a documented fictional premise, hooks, script, creative direction, storyboard, visual and voice prompts, sound, editing, captions, QC plan, and publishing copy. |
| Assisted | Generate the blueprint and available assets through authorized tools. Allow partial automation, imports, and editor handoffs. | Approved blueprint, asset inventory, provenance and rights, available assets when supplied or created, and a handoff identifying pending manual work. Compatible tools already available to the agent are optional. |
| Full Production | Automate asset and audio generation, timeline composition, subtitle synchronization, rendering, and final video QC, with human decision points. | Partial support. A manual render can exercise intake and QC with explicit provenance. Record the QC result independently of Full Production capability. The mode remains partial even when the fixture passes. |

## v0.1 requirements

| ID | Requirement | Owning specification |
|---|---|---|
| R1 | Install a single portable skill bundle and load guidance relevant to the requested stage. | [Skill specification](04_SKILL_SPECIFICATION.md) |
| R2 | Reuse channel profiles and visual presets, with typed inheritance across nine configuration domains and project snapshots. | [Data schemas](06_DATA_SCHEMAS.md) |
| R3 | Accept user references, report actual access, and derive reusable original direction grounded in observed characteristics. | [Workflow](05_WORKFLOW_DESIGN.md) |
| R4 | Produce niche-appropriate strategy, ideas, source-backed research, fact-checking, hooks, scripts, timed storyboards, visual prompts, and continuity guidance. | [Skill specification](04_SKILL_SPECIFICATION.md) |
| R5 | Produce clean and expressive narration, casting, pronunciation, dialogue, voice direction, and manual ElevenLabs materials when relevant. | [Providers](07_PROVIDER_ARCHITECTURE.md) |
| R6 | Produce planned sound, captions, edits, asset handoff, QC and publishing packages for selected platforms. | [Workflow](05_WORKFLOW_DESIGN.md) |
| R7 | Record approvals, controlled skips, versions, and reviewable revision impact. Resume from disk in either agent. | [Workflow](05_WORKFLOW_DESIGN.md) |
| R8 | Operate without requiring paid services, media-generation endpoints, or third-party runtime dependencies. Handle unavailable tools and require explicit authorization before any paid execution. | [Architecture](03_SYSTEM_ARCHITECTURE.md), [Providers](07_PROVIDER_ARCHITECTURE.md) |
| R9 | Ship validation, installation and usage docs, automated tests, and recorded manual evaluations. | [Testing](08_TESTING_STRATEGY.md), [Plan](09_IMPLEMENTATION_PLAN.md) |

Release scope ends at a creator-facing package and limited supplied-render QC intake. Blueprint and Assisted packages report approved planning separately from editorial review, media availability, playback, render and publishing readiness. A package provides usable target-specific editing views, identifies included and excluded media, and supports offline consistency validation and trusted-project comparison. Automated paid integrations, end-to-end rendering and auto-publishing are future work. Changing platform package details carry a verification date and source or a pending verification status.

Content quality is a release requirement. R4 includes audience-appropriate story structure, earned hooks, clear pacing, originality, visual potential, and a payoff that fulfills the opening promise. Evaluate these qualities against observable editorial criteria. Creative evaluation makes no prediction of virality. [Creative guidance](04_SKILL_SPECIFICATION.md) · [Editorial evaluation](08_TESTING_STRATEGY.md)

# ShortForge v0.1 Creative Studio implementation plan

**Status** · Milestones 1–4 approved for continued development. Milestone 5 authorized for evaluation, portability and release preparation. License selection and public release require a separate maintainer decision.

**Goal** · Deliver the Blueprint workflow, Assisted asset handling and editor handoff, and limited Full Production QC intake in a portable, resumable Agent Skill.

**Architecture** · One canonical skill bundle guides the agent through creative work. Python standard-library helpers validate configuration and record project state, versions and exact approvals in a local workspace. [PRD](02_PRD.md) · [Architecture](03_SYSTEM_ARCHITECTURE.md) · [Testing](08_TESTING_STRATEGY.md)

## Repository structure after implementation

```text
AGENTS.md                         Repository engineering instructions
README.md                         Install, invoke, resume and test
LICENSE                           Maintainer-selected release license
.gitignore                        Ignore runtime state and Python caches
docs/                             Product and engineering specifications
skills/shortforge/
  SKILL.md                        Discovery and direct reference routing
  references/                     Stage modules listed in the skill specification
  assets/                         Built-in defaults, presets and profile starter
  scripts/
    shortforge.py                 Workflow CLI
    project_state.py              State transitions, artifact integrity and storage
    validate.py                   Skill, configuration, project and package validation
tests/
  fixtures/                       Licensed or synthetic material and eval scenarios
  test_*.py                       Standard-library unit and CLI integration tests
.github/workflows/ci.yml          Cross-platform automated tests
```

Install from the canonical directory into each client’s discovery directory using a documented full copy. Keep installed copies and local project data out of version control. [Skill specification](04_SKILL_SPECIFICATION.md)

## Milestones and dependencies

Proceed in order. For deterministic behavior, add a failing check, implement the smallest relevant change, then rerun the check and related tests. For creative behaviors, define observable evaluation criteria before writing references. The T identifiers link to the [testing strategy](08_TESTING_STRATEGY.md).

| Milestone | Work and files | Exit evidence |
|---|---|---|
| M1 · Skill bundle and configuration | Create the entry point, workflow/profile routing, defaults and sample presets in `skills/shortforge/`. Implement typed merge and `validate.py skill` and `profile`. Add install and explicit invocation docs for both hosts. | T1 and initial T7. Nested overrides preserve sibling keys, arrays replace, invalid configuration is reported, and direct references resolve inside the bundle. Explicit profile routing works in each available client. |
| M2 · Durable state, approval and resume | Add `shortforge.py` and `project_state.py`. CLI commands are `init`, `status`, `record-artifact`, `decide`, and `resume`. Mutations use explicit workspace/project IDs and expected revision. Add `validate.py project`. | T2 and T3. A fresh process reports the same pending checkpoint. Changed artifacts and stale approval requests block advancement. Unrelated approvals and immutable history survive revisions. |
| M3 · Research, reference direction and creative outputs | Author `research.md`, `script.md`, `creative-direction.md`, `storyboard.md`, and `voice.md`. Define evidence and accessible reference fixtures. Produce scripts, timed storyboards, prompts, and applicable voice artifacts. | T4 and creative portion of T6. Each verified claim traces to evidence. Inaccessible media yields a documented access limit. Voice Design, clean narration, and model-specific derivatives are independently reviewable. |
| M4 · Post-production and package delivery | Author `post-production.md` and `publishing.md`. Add `validate.py package`; complete mode-specific delivery, manual tasks, asset intake and provenance, caption, sound and edit outputs, and QC workflow. | T5 and T6. Complete Blueprint offline for factual and fictional projects. Assisted hands off supplied assets or clearly documented gaps. A manual render tests QC without changing Full Production capability status. |
| M5 · Portability and release evaluation | Add the CI matrix, agent evaluation fixtures, usage docs and maintainer-approved release license. Publish reusable science documentary, stickman explainer and horror storytelling Blueprint examples. Run the official skill validator, agent smoke tests, and cross-agent resume. | T7 and T8 and complete recorded results from earlier milestones. The three release examples pass the editorial rubric. Record the actual platforms and clients tested and any release blockers. |

## Acceptance criteria

- **Skill and installation (R1, R9).** The official validator accepts the canonical bundle. Both clients install and discover it, support explicit invocation, and route standalone and stage-specific requests without unrelated references.
- **Focused interaction (R1, R4, R7).** The agent resolves resources from the actual discovered entry point, delivers focused requests without project setup, and uses exact current versions and explicit decisions for saved revisions and deliveries. Compare observed reads and creator-facing results with the [refinement checks](EVALUATION.md#creative-guidance-refinement-checks).
- **Configuration (R2).** All nine domains validate. Defaults, style preset, channel profile, and video overrides merge deterministically. Existing projects retain resolved configuration when an external profile changes, and an explicit update reopens dependent work.
- **Creative direction and research (R3, R4).** Accessible references yield traceable observations and original direction. Unavailable material has an explicit access outcome. Each verified claim links to evidence, and unresolved factual claims are kept out of asserted copy or qualified as uncertain.
- **Complete Blueprint (R4–R6).** A creator approves a package with strategy and ideas, research or a fictional premise, hooks, timed script, direction, storyboard, visual prompts, applicable voice artifacts, sound, editing, captions, QC plan and packages for selected platforms. A factual fixture and a custom-profile fictional fixture pass without external media generation.
- **Package integrity and readiness (R6, R9).** Offline validation rejects inconsistent source bytes, missing exports and incorrect derivatives even when inventory hashes are recomputed. Trusted-project validation detects snapshot drift. Planning approval requires structural checks and exact approved creative decisions. Media, editorial and publishing readiness retain pending items and documented exclusions. Target handoffs identify the approved cut and production order.
- **Voice usability (R5).** The recording handoff has clean and expressive narration, casting, pronunciation, speaker turns when applicable, voice direction and manual Voice Design copy when requested. Model-specific formatting names the model and interface and records official documentation or a pending fallback.
- **Persistent workflow (R7).** Approval binds exact versions. Valid skips carry rationale, mandatory gates enforce approval, and a later revision invalidates only dependents. Both agents resume from copied project state with the same valid decisions and next action.
- **Mode and provider boundaries (R8).** Assisted accepts authorized assets and offers an editor handoff when no tool is available. The Full Production preview records manual render provenance and a QC result while keeping Full Production partial. No paid execution, automated rendering, or publishing integrations are required for acceptance.
- **Release evidence (R9).** Automated suites pass on Windows, macOS and Linux, and client smoke and creative scenario results are recorded. Installation and resume steps are reproducible. Include a maintainer-approved open-source license.

## Decisions and scope tensions

- **Release license** remains for the maintainer to select. MIT is a candidate. Use Python 3.11+ and copy-based installation.
- **Provider and renderer choices** belong to later milestones. The v0.1 contracts are provider-neutral and used by the manual path. The first adapter and composition engine can be selected once test fixtures establish real needs.
- **Offline workflow and verification** coexist through supplied evidence, documented access limits, and manual fallbacks. Network verification may still be needed for current claims or platform requirements. The host model session is a separate prerequisite.
- **Automation and v0.1 scope** are reconciled by mode. Blueprint is complete, Assisted depends on available authorized capabilities, and Full Production remains partial until the automated pipeline is implemented and verified.

Present the Milestone 5 changes and actual verification evidence for independent review. Do not tag or publish before the maintainer resolves the remaining release gates. [Verification report](RELEASE_VERIFICATION.md)

# Testing strategy

Test the portable skill, deterministic local state and validation, and the quality of agent-led work. Keep automated test fixtures synthetic or licensed. Run the deterministic suite without network access or credentials.

## Planned coverage

| ID | Method | Observable checks |
|---|---|---|
| T1 | Unit and schema tests | Nine configuration domains, merge precedence, scalar and array replacement, empty lists, invalid types, unknown fields, unsupported versions, immutable snapshots and targeted profile revisions. |
| T2 | Workflow and authorization tests | Valid and invalid transitions, confirmed and disallowed skips, review bound to exact versions, stale decisions refused, independent approvals preserved, undeclared or unapproved paid operations unavailable. |
| T3 | Revision, storage and resume tests | Branching dependency graph, transitive invalidation, unrelated deliverables remain valid, subprocess restart, stale concurrent writes, interrupted registration, changed or missing files, Unicode and spaces, traversal and symlink escape, closed-directory copy. |
| T4 | Reference, evidence and voice fixtures | Accessible and partial reference material, inaccessible video URL, transcript-only limits, source locators, unknown rights, claim eligibility, clean versus expressive speech, multi-speaker mapping and safe fallback when model formatting cannot be verified. |
| T5 | Missing-provider and timeout fixtures | Unavailable, failed and declined actions produce manual tasks. Successful outputs require registered assets. A manual render passes or fails QC independently of Full Production support. |
| T6 | Offline CLI integration and end-to-end Blueprint evals | Fact-based project with bundled sources, fictional project with custom profile and recorded evidence skip, and revised project resumed in a fresh session. Validate required deliverables and all three platform packages. Exercise Assisted with no provider and with a supplied asset. |
| T7 | Agent activation and compatibility | Explicit and implicit activation in Codex and Claude Code, irrelevant request negative, standalone routing, install from the same bundle, cross-agent resume in both directions, and evidence that unrelated references stayed unloaded where client tracing permits. |
| T8 | Release portability and creative evaluation | Automated Windows, macOS and Linux runs. Human rubric scores source traceability, hook and story fit, timing and narration, originality and continuity, voice artifact usability, caption fit and feasible handoff. |

## Execution and reporting

- Run `python -m unittest discover -s tests -v` and the documented local validator commands using Python 3.11 and a then-current supported Python release on each target OS. At release, separately run `skills-ref validate skills/shortforge`. The official validator is a development check. [Agent Skills validation](https://agentskills.io/specification#validation)
- Test the business rules through normal CLI entry points as well as units. Use fixed expected fields, relationships and transitions. For agent outputs, judge a rubric of observable outcomes when wording legitimately varies.
- Record date, commit, command or scenario ID, OS, Python or client version, pass/fail/blocked status, and evidence location. Identify hosted and manual checks explicitly. A planned scenario, skipped test, or unavailable client cannot count as a pass.

## Editorial rubric

Score each dimension 0 when absent or broken, 1 when present but inconsistent, and 2 when demonstrated throughout. For reusable release examples, require a 2 for hook integrity and payoff, and at least 1 for every other dimension. Record artifact excerpts or scene IDs behind each score.

| Dimension | Evidence for a score of 2 |
|---|---|
| Hook quality | The first line or shot creates a specific reason to watch and makes a supportable promise. |
| Clarity | The premise is clear, with necessary terms and context introduced before they matter. |
| Storytelling | Beats build a discernible arc and each advances tension, understanding, or emotion. |
| Originality | Angle and execution show original choices. Reference characteristics are transformed and credited where required. |
| Pacing | Timing fits the runtime. Density, pauses and transitions follow the beats without forcing a rush. |
| Audience fit | Language, framing and complexity suit the intended audience and its motivations. |
| Visual potential | Scenes carry information or emotion through actionable compositions, motion, or edits. |
| Payoff | The ending resolves the opening promise, including any deliberately opened loop. |

Plan complete Blueprint scenarios for science documentary, stickman educational or psychology explainer, horror storytelling, gaming content, product showcase, and character-driven storytelling. Ship the first three as complete reusable v0.1 examples. Use them for T6 and T8 with at least one factual ledger, one educational visual metaphor, and one fictional tension arc. The remaining three are planned examples and evaluation scenarios.

## Verification status

Milestone 1 covers the configuration and bundle checks in T1 and begins T7 with documented install paths. Later milestones cover state snapshots, the remaining tests, live agent and cross-platform verification, and manual media QC. Record actual runs in each milestone handoff.

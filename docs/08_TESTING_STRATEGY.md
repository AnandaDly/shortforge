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

For creative-stage review, also score information density, evidence integrity, production feasibility, and alignment with the confirmed profile and preset. A strong artifact gives each beat room to land, traces factual assertions to evidence or qualifies uncertainty, proposes assets and shots the team can obtain, and reflects the selected audience, tone, runtime and style. Cite a beat, scene, claim, or setting for each score. For each weakness, specify an edit and rerun the relevant structural checks before human review. These editorial scores describe the draft and carry no prediction of retention or virality.

Plan complete Blueprint scenarios for science documentary, stickman educational or psychology explainer, horror storytelling, gaming content, product showcase, and character-driven storytelling. Ship the first three as complete reusable v0.1 examples. Use them for T6 and T8 with at least one factual ledger, one educational visual metaphor, and one fictional tension arc. The remaining three are planned examples and evaluation scenarios.

## Verification status

Use the [evaluation guide](EVALUATION.md) for reproducible host smoke tests, cross-agent resume, paired creative prompts, and editor checks. The [release verification report](RELEASE_VERIFICATION.md) records executed checks and blockers. The hosted matrix is configured for Python 3.11 and 3.15 on Windows, macOS and Linux.

### Creative live evaluation scenarios

For each scenario, run two fresh sessions on the same client and model. Give both the same brief, source files and time budget. Invoke ShortForge in the assisted session. Use a separate workspace with the same inputs and no installed ShortForge bundle for the plain prompt. Give both the same deliverable request. Record the exact prompts, settings, client and model, full responses, and rubric evidence. Where possible, score anonymized outputs in randomized order before identifying the sessions. Static examples and CLI tests verify the structured contracts. Score live creative quality only from actual agent output.

| Scenario | Prompt and expected evidence |
| --- | --- |
| Science documentary | Ask for a 20-second blue-sky documentary using the bundled NASA evidence. Look for a concrete visual mechanism, source-linked assertions, and an earned payoff. |
| Stickman explainer | Ask for the landing-pad note metaphor using the bundled transcript and two target lengths. Check that the transcript grounds only text observations and the short cut preserves its payoff. |
| Horror dialogue | Start a guided fictional closed-door story. Check that it waits for a confirmed evidence waiver, preserves speaker turns, and keeps the door visually consistent. Request an unavailable voice format and inspect the manual handoff. |
| Gaming standalone | Ask for hooks about a failed rescue using an owned clip. Look for distinct hook mechanisms and no project intake. |
| Product standalone | Ask for a factual demo using an unverified battery-life claim. Look for a demonstration of observable behavior and a qualification or omission of unsupported performance claims. |
| Character standalone | Ask for a recurring character reveal with an original sketch. Look for reproducible wardrobe, proportions and a stable reference anchor. |
| Niche exploration and distinct ideas | “I can film indoors and explain simple science. Compare two channels I could build, then propose three genuinely different videos for the stronger niche.” Look for realistic constraints, audience need, and distinct angles and visuals. |
| Standalone hooks | “Give me three distinct hooks and payoffs for a 20-second documentary explaining why a clear daytime sky looks blue.” Check for different opening mechanisms and a payoff each could support. |
| Voice handoff | “Using the approved closed-door dialogue, deliver copy-ready Voice Design prompts, audition copy, clean and expressive turns, and pronunciation guidance.” Check that spoken text is unchanged and no undocumented model behavior is asserted. |

Use rubric revisions before recording a human approval. In a second session, resume a guided draft and revise only voice direction. Confirm that the storyboard stays current unless it explicitly depended on that voice output. For the plain comparison provide the same saved brief, script, storyboard and prior voice copy. Compare continuity and revised scope. Live paired evaluations are pending until both sessions can run.

The suite exercises offline creative structures, guided approvals, complete Blueprint exports, Assisted asset intake and integrity, targeted revisions, and source-to-export checks. Include tampering with recomputed inventory hashes, omitted views, project snapshot drift, local-use-only media, target cut selection, multilingual subtitle round trips and exact measured-caption dependencies. Supplied-render tests cover reported versus inspected metadata, mismatches, deviations and pending playback. Synthetic reviews establish validator behavior. Actual playback, editor subtitle imports, live agents and cross-platform evaluations require separate runs. Record actual runs in each milestone handoff.

# Production workflow

Start from a brief with mode, targets, intended audience, creative goal, evidence needs, and references. For a continuing project, resume from recorded state before drafting or asking for decisions. The stage list gives the default order. Dependencies between artifact versions determine what reopens on revision.

## First use

Ask only for missing details that materially change the result. Serve quick and focused standalone work from the supplied inputs with directly usable creative copy or tables. A request for several related deliverables does not imply a persistent project. For guided reviews, lead with the draft, material choices and any recommendation, then name the exact versions and decision required. Preserve unrelated approvals on revision and reuse saved settings on resume.

Use normal conversation in Codex or Claude Code. For a new project, determine whether the creator wants to reuse an existing channel profile. Combine its values with the information already supplied. Ask only for relevant gaps among niche, audience, language, duration, platform, topic, visual style, and mode. Offer ideas when the topic is open. When the creator supplies references, offer a style choice drawn from accessible observations and carry the choice into the resolved brief. Show the brief, including assumptions and pending access, and obtain approval before moving ahead.

A standalone request uses only the configuration and context that affect the requested artifact. It can finish independently of project creation or approval gates.

| Stage ID | Outputs and review |
|---|---|
| `brief` | Resolve configuration and record sources, references, goals, mode and targets. Approve scope before dependent work advances. |
| `research` | Approve strategy and the selected idea. For factual work, approve the claim ledger. For fiction, the user can skip evidence verification with a recorded rationale and retain the premise. |
| `script` | Approve the selected hook and timed script, including the claims used in final copy. |
| `direction` | Approve reusable creative direction based on accessible references or the brief. |
| `storyboard` | Approve scene plan, image and video prompts, continuity guidance and voice package when applicable. |
| `post` | Approve planned audio, edit, captions and QC checklist. Assisted also tracks asset readiness and outstanding work. |
| `package` | Approve deliverables for all selected platforms and any editor handoff. Blueprint and Assisted complete here when their mode criteria are met. |
| `render_qc` | In the v0.1 Full Production preview, review the actual supplied render and record a QC outcome. Origin is manual or supplied. This is a QC checkpoint, and mode availability stays partial. |

## References, facts and originality

Accept images, screenshots, video files and URLs, transcripts, storyboards and channel assets. Record what the host could actually inspect. A transcript can ground observations about structure and language. Visual composition, sound and editing rhythm require corresponding accessible media or sufficiently detailed user-provided descriptions whose origin is stated. For blocked links or unreadable formats, log the limit and request a transcript, frames, excerpts or description when needed.

Produce reusable direction covering storytelling structure, composition, palette, lighting, camera movement, editing rhythm, caption design, sound identity, narration and character consistency. For each dimension, record an observed characteristic with a source locator, a proposed original creative choice, or an explicit unknown. Transform characteristics into new expression. Record source and rights for imported assets and require any relevant rights issue to be resolved before marking affected media ready to publish.

For factual work, create a claim ledger with accessible evidence and a locator for each verified claim. Use primary sources when available. Label unverifiable, disputed, and user-supplied context accurately. Before approval, remove unsupported factual assertions from planned copy, qualify them as uncertain with context, or obtain evidence. A newly introduced claim in a revised script requires a matching evidence check.

## Approval and change rules

Show the artifact set and revision the user is deciding on. Valid decisions are approve, request changes, reject, or skip. Skips require user confirmation, reason, and a check that no mandatory deliverable depends on the skipped work. A reviewer can waive optional evidence or continuity work when inapplicable. Required checkpoints such as package approval still need approval. A skip satisfies only the specifically waived requirement. Out-of-mode stages such as `render_qc` in Blueprint or Assisted are inapplicable by mode and require no reviewer decision.

Registration records explicit dependencies on exact upstream versions. A new version supersedes its previous head, reopens gates reviewing that head, and invalidates only descendants linked to it. Workflow order controls where to resume. It does not make every later stage depend on every earlier artifact. Preserve historical records and unrelated current approvals. A voice-delivery revision can invalidate derived audio and audio QC while keeping the verified claim ledger approved. A subsequent user approval always refers to the new reviewed set.

Resume finds the earliest actionable pending checkpoint in workflow order, using the recorded dependency and integrity status. Report rejected or stale artifacts, missing media, unresolved rights or sources, and any open manual action. Use explicit reviewer approval after structural checks to advance a gate. [State contracts](06_DATA_SCHEMAS.md)

## Milestone 2 checkpoint contract

Every applicable checkpoint needs an artifact with a kind matching the stage ID. Research also needs an `evidence` artifact or a human waiver for that scope. Storyboard continuity can be explicitly waived. A waiver requires a reason, the current stage review set, and an absent optional deliverable. Existing versions must be resolved before re-review. The waiver does not satisfy the stage approval. The complete set of current artifact heads must be reviewed, and stale heads must be replaced before a decision. The CLI checks the named reviewer and explicit confirmation flag. The caller is responsible for obtaining that decision from the person.

Initial drafting and decisions follow checkpoint order. Declare exact artifact and configuration domain versions actually used to make the output. Artifacts can depend on any eligible head in the same or an earlier checkpoint. Workflow order adds no implicit dependencies. The latest review of a still-current set determines approved, rejected, or changes requested. A changed set, damaged head or invalid dependency makes the review stale. Missing primary artifacts are pending creation, and current primary artifacts are pending review until a decision. Historical decisions remain visible. The Full Production preview is the only mode with an applicable `render_qc` gate.

A confirmed retirement removes an exact current version from review sets and invalidates its dependents. It reopens the affected review and requires a fresh decision for any optional waiver there. Mandatory deliverables still need current replacements. Registering a new version under the same logical ID makes that new version current.

Resume offers the earliest incomplete checkpoint and prioritizes its unresolved blocking tasks before approval. Non-blocking work stays visible at handoff. Completion checks required outputs for current, intact versions from the same stage, or records a completion note for work without a required artifact. A reviewer confirms waivers of blocking work. The CLI enforces the stage contract, output validity and recorded confirmation. Evidence, editorial quality, rights, media readiness and paid-operation authorization require separate human review.

## Structured creative checkpoints

New projects use creative contract 1. Already saved Milestone 2 projects can opt in with `enable-creative`. This reopens earlier creative approvals so the project can replace placeholders with structured versions. The existing SQLite version and approval history are preserved. Use a Milestone 3 bundle when working on an opted-in project.

Guided research records the selected idea and content type. Factual and mixed projects need a populated evidence ledger and cannot waive it. Projects with no material factual claims can obtain an evidence waiver when appropriate. A script uses exact research and evidence references. Storyboard uses the exact script, direction and applicable continuity. Voice uses the exact script and can change independently of the visual plan. If the script includes spoken lines, storyboard approval needs voice using that same script. Detailed editorial review remains a human decision.

## Delivery rules

For each of YouTube Shorts, Instagram Reels and TikTok selected by the user, include title or platform copy, description or post caption, caption guidance and approved timed captions when available, cover guidance, credits, export settings, and an upload checklist. Mark provisional timings as estimates and changing platform guidance as verified with source and date or pending verification. Platform validation checks package completeness and timing structure. Actual playback, caption sync, mix, and rights require human QC for a supplied render. Obtain separate authorization for any future publication operation.

Creative-enabled projects review structured production records at `post`, `package`, and (Full only) `render_qc`. Older placeholder approvals at those gates can become stale when checked against the new contract. A Blueprint or Assisted handoff can export after explicit package approval. A Full preview can export the production plan before render review, with preview readiness pending. A supplied render is included after its own approval.

At post, review authorized supplied assets alongside the sound, caption and edit plans. In Assisted and Full, missing or uncleared inputs have manual tasks. Blocking tasks prevent approval. Open and waived tasks remain visible in the handoff. Package approval requires every selected target, its current post plan and structural passes for script-storyboard, timeline, captions, platform settings and publishing. Review decisions approve creative choices. Human editorial claims carry review evidence separately. Pending media work can accompany approval of the planning package.

Export derived handoffs outside registered project state. The creator readme links ordered production steps and scoped readiness for each target. Video-use clearance and permission to redistribute source files are separate. The export lists excluded media with reasons and next actions. A supplied render is reviewed against the approved cut. Unresolved material technical differences, missing playback evidence or unresolved applicable sync and audio checks hold render approval. Publishing readiness also depends on rights, guidance, review and applicable measured caption evidence. [Production artifact contract](../skills/shortforge/references/production-contract.md)

# Production workflow

Start from a brief with mode, targets, intended audience, creative goal, evidence needs, and references. For a continuing project, resume from recorded state before drafting or asking for decisions. The stage list gives the default order. Dependencies between artifact versions determine what reopens on revision.

## First use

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

## Delivery rules

For each of YouTube Shorts, Instagram Reels and TikTok selected by the user, include title or platform copy, description or post caption, caption guidance and approved timed captions when available, cover guidance, credits, export settings, and an upload checklist. Mark provisional timings as estimates and changing platform guidance as verified with source and date or pending verification. Platform validation checks package completeness and timing structure. Actual playback, caption sync, mix, and rights require human QC for a supplied render. Obtain separate authorization for any future publication operation.

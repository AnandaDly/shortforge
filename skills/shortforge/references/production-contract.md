# Production artifact contract 1

Use UTF-8 JSON with `schema_version: 1` and `kind` matching the checkpoint. New production review uses the existing creative-enabled project contract. Record exact upstream versions with `--depends` and the current applicable domains using `--domain`.

| Record | Required inputs |
| --- | --- |
| `post` | Exact script and storyboard, plus voice when the script has speech. Include every available media or alignment file referenced. Domains are audio, captions, editing, platform, production and visual. |
| `package` | Exact approved post plan. Domains are captions, editing, platform and visual. |
| `render_qc` | Exact approved package and actual `supplied-render` version in Full Production. Domains are platform and production. |

Register available production files as `media` at `post`. Register the render bytes as `supplied-render` at `render_qc`. Include applicable same-stage files in the human review set. Project validation checks current registered hashes. The standalone production validator checks plans using explicit JSON inputs and resolved settings. Available media and Assisted tasks require the persistent project context.

## Post-production

`targets` maps all selected platform IDs to `timelines` IDs. Each plan has `id`, `duration_ms`, `timing_basis: "estimated"`, `pacing`, `grade`, `mix`, `continuity`, `edits`, `audio`, and `captions`. Edits match storyboard `scene_id`, order and offsets. Include `asset_ids`, `purpose`, `cut`, `motion`, `overlay`, and `effects`. Shared timelines must validate against each assigned target. Include a nonempty `checklist`; Assisted and Full also need `editor_handoff`.

- **Assets** include `id`, `role`, `category`, `source`, `requirements`, `status` (planned, missing, available), `origin` (planned, imported, manual, tool), `rights` (cleared, unknown, restricted), and `uses`. Each use has a `target`, `scene_ids` and `segment_ids`, with at least one anchor. Categories reuse the creative source categories except mixed, plus narration, dialogue, music, ambience, sfx, captions and graphic. List each mixed component as an asset. Available assets need `provenance` and `artifact_version`. Tool assets also need `provider`, `model`, and matching succeeded capability evidence. For missing, planned or uncleared items add `limitations` and, in Assisted and Full, a `task_id` at post. Waived work remains an explicit limitation.
- **Capabilities** include `id`, `operation`, `checked_at`, `origin` (host, user, manual), `status` (available, unavailable, succeeded, failed, deferred, declined, unauthorized), `detail`, boolean `paid`, and `output_versions`. Only succeeded records carry registered media outputs and those appear in inventory. Host success or failure records the provider and model. Paid execution records need `authorization` with `reviewer`, `scope` and `cost_limit`.
- **Audio cues** have `id`, `track` (narration, dialogue, music, ambience, sfx, silence), `start_ms`, `end_ms`, `scene_ids`, `segment_ids`, `purpose`, `source_requirement`, and `mix`. Use `asset_id` for sounding cues and omit it or use null for silence. Overlap between tracks accommodates music and room tone under speech.
- **Captions** record boolean `enabled`, effective `style` (all applicable caption settings except enabled), `timing_basis`, `cues`, and `omissions`. Each cue has `id`, `segment_id`, `kind` (speech or non-speech), `text`, and start and end offsets. Speech cues link `speaker`; non-speech cues give a `reason`. Omissions have segment ID and reason. Preserve approved text through segmentation and line breaks. Cues are positive, ordered, non-overlapping and bounded. Estimated cues also fit within their script segment. Supplied measured cues reference `alignment_version`, describe `alignment_source`, and mark `verification` as verified or pending.

## Publishing and QC

`package.targets` contains every selected target. Each entry includes `timeline_id`, `title`, `description`, `cta`, `cover`, `caption_guidance`, `hashtags`, `rights_note`, `credits`, `export_settings`, `upload_checklist`, `manual_steps`, and `guidance`. A credit names `asset_id`, `rights`, and `text`. Effective export settings contain aspect ratio, resolution, frame rate and target duration. Guidance status is verified or pending, with a scope note. Verified entries also record `verified_at` and official HTTPS `sources`. Top-level `limitations` remain visible in the handoff.

`package.qc` covers editorial, script-storyboard, evidence, continuity, voice, assets, rights, captions, timeline, platform-settings, publishing, and playback. Each check has an `id`, `status` (pass, fail, pending, blocked, not_applicable), `method` (structural, human, playback), and `note`. Failed or blocked checks prevent package approval. Pending production steps can accompany a planning handoff. Playback passes belong to the supplied-render review.

`render_qc` has `target`, `origin` (supplied or manual), `provenance`, `rights`, `render_version`, `observations`, `issues`, and `checks` for playback, sync and audio. Optional `technical` records the source, reported or inspected method, and any available duration, width, height or frame rate. A passed check needs playback method, reviewer, observed date and evidence. Approval requires playback pass, resolved sync and audio, cleared rights and no outstanding issues. Use not_applicable for genuinely irrelevant sync or audio checks and document why. The CLI performs a basic MP4/MOV or WebM container intake check. Actual playback is reviewed by a person.

## Export

After approval, `export-package` creates a fresh directory with Markdown, exact registered JSON, target script and voice copy, applicable SRT and WebVTT, and rights-cleared supplied media. Version 2 provider voice coverage is complete, partial, unavailable or not requested per target. The manifest records missing turns and declared synthesis status separately. The manifest lists exact source versions, byte hashes, reviewed project and configuration snapshot, timing basis, tasks and limitations. An offline manifest check verifies inventory consistency. Include the project when validating against the current review state.

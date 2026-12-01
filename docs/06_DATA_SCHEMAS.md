# Data schemas

Schema version 1 uses UTF-8 JSON records and SQLite-backed project metadata. In the tables below, fields are required unless marked optional. IDs are stable within their scope. Persist timestamps in UTC in ISO 8601 format, durations and time offsets as nonnegative integer milliseconds, and registered paths as project-relative strings with forward slashes. Use lowercase ASCII letters, digits and single hyphens for project, profile and preset IDs. Check supported enums, record shapes, unknown fields and cross-record references with the local validator.

## Configuration

A preset or channel profile is an object with integer `schema_version`, string `id` and `label`, and a `config` object with any subset of the domains below. A channel profile can name an optional `preset_id`. Video-specific overrides contain only a `config` object. A video may select a different preset during intake, after which the selected preset is persisted alongside the channel profile identity.

Apply layers in order from lowest to highest priority: defaults, selected style preset, channel profile, video-specific overrides. Recursively merge objects by key. Replace arrays and scalar values as a whole. An empty array clears an inherited list. Omitted fields inherit, and empty objects make no changes. Reject null values, unknown keys and type mismatches. Validate each layer as a partial object and the resolved snapshot as a complete usable configuration. Interpret optionals as absent when no layer supplies them. Store the resolved configuration plus each layer's ID or digest when captured. Each snapshot references an immutable version per configuration domain. Carry forward unchanged domain versions and create new versions only for changed values. Deliverables link to the domains they actually use.

| Domain | v1 fields and types |
|---|---|
| `content` | `niche`, `tone`, `goal` strings, `language` language tag, `topics` string list |
| `audience` | `description`, `knowledge_level`, `locale` strings, `interests` string list |
| `visual` | `style`, `composition`, `lighting`, `camera` strings, `palette` list of hex RGB colors |
| `voice` | `casting`, `delivery` strings, `speakers` list of objects with unique string `id` and string `role` |
| `audio` | `music`, `effects`, `mix_notes` strings |
| `editing` | `rhythm`, `transition` strings, positive integer `target_duration_ms` |
| `captions` | Boolean `enabled`, `style` string, optional positive integer `max_lines` |
| `platform` | Nonempty unique `targets` list from `youtube-shorts`, `instagram-reels`, `tiktok` |
| `production` | `mode` enum `blueprint`, `assisted`, `full`; Boolean `allow_optional_tools` |

Defaults supply all required fields and sensible empty lists for unspecified preferences. The provisional settings are 9:16, 1080 × 1920, 30 FPS, 150 words per minute, two caption lines, 30 seconds, Blueprint mode, and optional tools disabled. User preferences can override them. Confirm relevant inherited settings in the resolved brief. Optional tool preference records intent and grants no execution permission.

### Optional configuration fields

All optional strings in the following table are nonempty. Lists replace wholesale under inheritance. Nested records merge by field and reject unknown keys. Use the [bundle schema](../skills/shortforge/assets/config.schema.json) for exact types and validation.

| Domain | Optional extensions |
|---|---|
| `content` | `storytelling_frameworks`, `hook_preferences` and `restrictions` string lists, `cta_style` string |
| `audience` | `motivations` string list |
| `visual` | `aspect_ratio` as positive whole-number width and height separated by a colon, `resolution` with positive integer `width` and `height`, positive numeric `frame_rate`, `asset_sources` string list, and `continuity` with optional `characters` and `visual` notes |
| `voice` | `provider_preferences` string list, `accent` string, positive integer `words_per_minute`, `provider_voice` pair of `provider` and `voice_id`, and `pronunciations` list of `term` and `guidance` records |
| `audio` | `ambient` string |
| `editing` | `shot_duration` with optional positive integer `min_ms` and `max_ms`. When both are set, minimum must not exceed maximum. |
| `captions` | `font`, `position`, `highlighting` strings and hex RGB `color` |
| `platform` | `overrides` keyed by supported target ID. Each value can provide positive integer `target_duration_ms`, `aspect_ratio`, `resolution`, `frame_rate`, `cta_style`, and `caption_style`. Apply these to target-specific outputs after inheritance. Overrides for unselected platforms can be retained for reuse. |
| `production` | `budget` with uppercase three-letter `currency` and zero-or-positive integer `max_minor_units`, expressed in the currency's minor units. |

When present in the resolved base settings, paired fields in `visual.resolution`, `provider_voice` and `budget` are mandatory. Individual partial layers may inherit the other half from an earlier layer. Platform override records can omit one dimension and inherit it from the base. Provider preferences, voice IDs and budgets express intent and grant no execution authority.

### Effective settings and semantic checks

- Cross-multiply integer ratio and resolution dimensions after merging. Equivalent ratios such as 18:32 are accepted. Partial resolution changes inherit the other dimension and the ratio from earlier layers. A conflict is an error with guidance to supply matching dimensions or ratio. The validator preserves the values supplied.
- A shot minimum above the maximum or the target runtime is an error. A maximum above the runtime produces a CLI advisory on stderr while the command succeeds. A feasible edit can choose shorter shots.
- Apply the selected platform's overrides after all base layers. Map `aspect_ratio`, `resolution`, and `frame_rate` to visual settings, `target_duration_ms` to editing, `cta_style` to content, and `caption_style` to caption style. Effective resolution inherits individual dimensions. Validate every selected target and preserve unselected target definitions for reuse. `resolve_platform` returns an independent copy and refuses unknown or unselected IDs. Target overrides are creative choices. Check current platform limits separately.
- Empty objects preserve inherited values, including an inherited `provider_voice`. The current format supports replacement and list clearing. It has no unset operator.

### Standard-library schema subset

The supported validation keywords are `type`, `const`, `enum`, object `properties`, `required`, and boolean `additionalProperties`, array `items`, `minItems`, and `uniqueItems`, string `minLength` and `pattern`, and numeric `minimum` and `exclusiveMinimum`. Root `$schema` declares Draft 2020-12. Root `$defs` and local, acyclic `$ref` support reuse. References allow annotation siblings. Unknown or inapplicable constraints fail the schema audit, including in unused definitions.

Supported annotations are `title`, `description`, `$comment`, `examples`, `default`, `deprecated`, `readOnly` and `writeOnly`. They carry metadata and do not populate settings. ShortForge uses Python regular expressions, requires actual integer values for integer fields, rejects duplicate JSON keys and non-finite numbers, and relaxes required object fields for partial layers. Replaced arrays still require valid complete entries. Cross-field checks and platform projection are ShortForge rules beyond the structural JSON Schema.

## Project and history records

SQLite schema version 2 uses `PRAGMA user_version` and tables for project metadata, snapshots, configuration domain versions, artifacts, decisions and manual tasks. Writes compare the project revision in an immediate transaction. Exact references and layer identities use JSON columns. Configuration snapshots store resolved values through domain version references plus IDs and SHA-256 digests of layer JSON. A partial patch retains provenance and appends its filename and digest. A full reconfiguration resolves a fresh set of layers from defaults. Base settings and effective platform projections are separate in the read report.

Version 2 adds `blocking`, `requires_output`, and `completion_note` to manual tasks, plus history and retirement tables. Task history records the before-update project revision, timestamp, decision fields, and human reviewer when confirmed. Retirement records attach to exact historical artifact versions. Only the latest unretired version of each logical artifact can be current. Payloads remain under generated relative paths in `artifacts/`. An interrupted registration may leave a file that appears only in `unregistered_files`.

Run `migrate` explicitly for a version 1 project after backing up its closed directory. The migration advances the revision and preserves existing snapshots, artifacts, and approval decisions. Legacy tasks start non-blocking. Previously recorded outputs imply an output requirement and are checked under current rules. A completed legacy task with no outputs carries its existing reason as the completion note. The migration records each legacy task's last saved state. Earlier task changes that version 1 overwrote cannot be reconstructed. Ordinary status and resume leave legacy files untouched and give migration instructions.

| Record | Required fields and invariants |
|---|---|
| Project | `schema_version`, `project_id`, integer `revision`, `created_at`, `updated_at`, current configuration snapshot reference. Mode and targets come from that snapshot. |
| Artifact version | `artifact_id`, integer `version` starting at 1, `kind`, `stage_id`, `relative_path`, lowercase hex `sha256`, `created_at`, `dependencies` of exact artifact ID/version pairs, including relevant configuration domain versions. Heads map each logical ID to its latest registered version. Reject self-dependencies and cycles. |
| Decision | `decision_id`, `stage_id`, `action` from `approve`, `request_changes`, `reject`, `skip`, `reviewer`, `decided_at`, reviewed `project_revision` and exact `artifact_versions`. Require `reason` for skips, changes, and rejections. Derive staleness from versions and dependency status. |
| Manual task | `task_id`, `stage_id`, `capability`, `reason`, `next_action`, `status` from `open`, `done`, `waived`, and optional `output_versions`. A waiver records the decision or reason that makes it acceptable. |
| Reference | `reference_id`, `kind`, `source_locator`, `access` from `inspected`, `partial`, `inaccessible`, `rights` from `cleared`, `restricted`, `unknown`, and `observations` with dimension, claim, and source locator. Include `access_note` for partial and inaccessible inputs. Reference media remains private by default. |
| Evidence and claim | Evidence records have `evidence_id`, `source_locator`, `title`, `accessed_at`, and `finding`. Claims have `claim_id`, `text`, `status` from `verified`, `unverified`, `disputed`, `user_supplied`, and `evidence_ids`. Verified claims require a usable evidence link. |
| Media asset | `asset_id`, `role`, registered artifact version, `origin` from `imported`, `manual`, `tool`, `source`, and `rights`. Render records additionally include timing and review references when measured or reviewed. |
| Capability result | `capability`, `origin` from `host`, `user`, `manual`, `status` from `available`, `unavailable`, `succeeded`, `failed`, `deferred`, plus `detail`. A succeeded output requires registered artifact versions. Optionally record provider/model, user authorization reference, and checked date. |

## Deliverable data

Use structured JSON for fields the workflow checks and optionally companion Markdown for creative copy and reviewer-facing material. Every timed artifact declares `timing_basis` as `estimated` or `measured`. Use half-open start/end offsets with end greater than start. Validate timing against declared duration, with caption cues ordered and non-overlapping within a track.

| Deliverable | Minimum validation fields |
|---|---|
| Script | Hook options, selected hook ID, segment IDs, spoken lines, claim IDs for factual assertions, and estimated duration. |
| Direction | Dimensions from the [workflow](05_WORKFLOW_DESIGN.md), observation locators where available, original creative choices, and known gaps. |
| Storyboard | Scene IDs, segment IDs, start/end, visual composition and action, image/video prompts, optional continuity IDs. |
| Voice package | Clean spoken text by segment and speaker, separate expressive direction, casting, pronunciation, speaker turns when applicable, voice direction sheet, and requested model formatting provenance. |
| Post-production plan | Sound cues, edit instructions, caption tracks or caption plan, asset inventory where applicable, review checks and outstanding manual steps. |
| Publishing package | Target ID, platform copy, caption plan or track, cover guidance, credits, export plan, upload checklist, and guidance verification status with source and date when verified. |

For optional deliverables that are inapplicable, record a reason against the affected stage. Store rendered media and source files outside JSON. The implementation plan tracks the remaining post-production and publishing contracts. [Implementation plan](09_IMPLEMENTATION_PLAN.md)

### Creative artifact contracts

The installed bundle includes version 1 compatibility and the refined version 2 fields, guided dependency rules, timing advisories and export formats. Artifact versions are independent of persisted SQLite schema versions. [Bundled creative artifact contract](../skills/shortforge/references/creative-contract.md)

### Production contract 1

The `post`, `package`, and `render_qc` artifact kinds carry production, publishing, and supplied-preview data. Registered media uses kind `media` at post or `supplied-render` at render QC. The production contract defines separate source redistribution permission, exact measured caption provenance, readiness QC evidence and render comparisons. Approval validates dependencies and effective settings. Manifest format 2 records hashes, exact source references, configuration, media inclusion decisions, target view paths, timing provenance and readiness. Offline validation checks those relationships and regenerates expected views. Trusted-project validation additionally checks current review state. Format 1 exports require regeneration for format 2 validation. [Bundled production contract](../skills/shortforge/references/production-contract.md)

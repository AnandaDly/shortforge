# System architecture

## Components and boundaries

| Component | Responsibility |
|---|---|
| Portable skill bundle | Agent-facing interaction, creative reasoning, provider selection and document generation. One canonical directory contains references and local support files. |
| Workflow CLI | Records state changes, artifact versions, explicit decisions, and manual work. Reports integrity problems and next actions without relying on conversation history. |
| Local validation | Validates configuration, structural output, prerequisites, links, and artifact integrity. Human reviewers judge creative, evidentiary and media quality. |
| Workspace | Holds reusable configuration and per-project snapshots, SQLite state, and immutable artifact files. Runtime data is outside the installed skill directory. |
| External tools and editors | Optional capabilities used through host permissions or manual handoffs. Inputs and outputs are registered with capability, origin and status when relevant. |

Creative drafting is agent-driven. Resume and version checks are deterministic. Python 3.11+ and SQLite from the standard library support the default local workflow. The host agent itself still needs a working session and may have its own connectivity requirement.

## Persistence and portability

- Select the workspace explicitly. Store profiles in `.shortforge/profiles/` and projects in `.shortforge/projects/<project-id>/`. Each project holds `state.sqlite3` and `artifacts/`. Use UTF-8 JSON for structured files and project-relative paths for registered files.
- Write immutable files within the project before committing their registration, dependency updates, and the project revision in one transaction. Serialize writes and compare the expected project revision. Use unique version paths and never overwrite registered files. A failed transaction may leave an unregistered file, which readers ignore. Read-only status and resume operations report integrity failures.
- Resolve and validate paths within workspace boundaries. Reject invalid project IDs, traversal, absolute artifact paths, symlink escapes, and changed or missing files before advancing an affected gate. Reject unsupported schema versions without mutation.
- For package exports, resolve the selected existing parent before creating a fresh output directory. This supports aliases in external destination parents and workspace roots. Reject output paths that lead out of the workspace through a link below its root, or pass through protected project state or the installed bundle. Create the output directory and files exclusively. Package-relative paths retain their link and traversal checks.
- Copy a closed project directory as a unit to move projects between clients and operating systems. Snapshot configuration in the project so resume requires neither the original channel profile nor its preset. v0.1 assumes a local filesystem with transactional SQLite support.
- If Python is unavailable, the agent can draft and save creative material for later registration. Durable approvals and resume await the CLI.

## Extension boundaries

Provider requests, results and manual tasks use the records in [data schemas](06_DATA_SCHEMAS.md) and the rules in [provider architecture](07_PROVIDER_ARCHITECTURE.md). Maintain storyboards, cue sheets, and captions as timed, provider-neutral deliverables for later timeline import. Add executable adapters when concrete tools enter scope. The v0.1 workflow requires neither a provider registry nor a renderer interface with unused methods.

Keep storytelling, content generation, and creative direction in the agent. The v0.1 design uses local validation and workflow utilities and leaves application frameworks, plugin engines, GUIs, and rendering abstractions outside the release.

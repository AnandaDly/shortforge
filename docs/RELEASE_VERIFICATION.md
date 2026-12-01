# v0.1.0 release verification

Evidence collected on 1 December 2026. The Milestone 5 baseline was `a8f32127daea28619d41a842865b6a1aefca8349`. The reviewed release commit is `de7d739b7aa0ceafd2554f275d3d959afae0f02b`. The corrected candidate is that commit plus the local export-path fix. The local environment was Windows NT 10.0.26300.0 with CPython 3.14.2.

## Automated verification and CI

| Check | Command or scope | Evidence |
| --- | --- | --- |
| Baseline | `python -m unittest discover -s tests -v` | 79 run, 78 passed, one skipped in 122.048 s. Symlink creation was unavailable. |
| Milestone 5 suite | `python -m unittest discover -s tests -v` | 80 run, 79 passed, one skipped in 105.869 s. Same Windows symlink restriction. |
| Corrected candidate suite | `python -m unittest discover -s tests -v` | 84 run, 82 passed, two skipped in 68.562 s. The macOS-only case did not apply, and Windows file symlink creation was unavailable. Directory junction coverage passed. |
| Local skill | `python skills/shortforge/scripts/validate.py skill` | Passed again on the corrected candidate. The Milestone 5 scan found 61 local Markdown links resolving within the bundle. |
| Representative configuration | `validate.py profile .../profile-example.json` and `validate.py resolve --channel .../profile-example.json --platform tiktok` | Passed. |
| Hosted CI | Windows, macOS and Linux with Python 3.11 and 3.15 | Two passed and four failed on the reviewed commit. No corrected candidate hosted run. |
| Git review | `git diff --check` and working-tree inspection | Passed. |

CI runs the standard-library suite, bundle validator, profile validation, target resolution, and one reproducible Blueprint package. Python 3.11 is the minimum. Python 3.15 is the current stable feature series at verification. The only local interpreter in use was Python 3.14.2. Hosted setup may download Python and Actions. Tests, validators and the sample build use local fixtures and require no provider credentials or media APIs. [Python releases](https://www.python.org/doc/versions/) · [Checkout releases](https://github.com/actions/checkout/releases/latest) · [Setup Python releases](https://github.com/actions/setup-python/releases/latest)

### Hosted CI on the reviewed commit

| Runner | Python 3.11 | Python 3.15 |
| --- | --- | --- |
| Ubuntu | Passed | Passed |
| Windows | Failed, six errors | Failed, six errors |
| macOS | Failed, six errors | Failed, six errors |

All four failed job logs report the same exception at `production_export.py:523`. It affected Assisted handoff, the three guided Blueprint exports, Full preview export, and manifest regeneration. The failures occurred in offline tests. Later validation and reproduction steps were skipped on those jobs. The logs do not print the requested and resolved temporary paths. [Hosted run 46570795679](https://github.com/AnandaDly/shortforge/actions/runs/46570795679)

The old guard compared the requested absolute spelling with `resolve()` and treated any difference as unsafe. A local Windows junction to the same approved workspace reproduced the exact exception at line 523 before the fix. The corrected export and example commands resolve the existing output parent before checking protected paths and creating the new directory. Manifest validation also resolves the supplied package's parent while retaining link checks inside the package. Tests cover successful canonical and aliased destinations, Windows path spelling, macOS temporary paths, collisions, traversal, protected aliases, workspace link escapes, and linked package contents. The corrected six-job matrix remains pending.

## Official Agent Skills and installation

Reviewed the current specification for required metadata and name, bundle structure, skill-relative links and progressive disclosure. ShortForge keeps its routing entry point and required stage resources inside the canonical bundle. Live selective loading still needs host evidence. [Agent Skills specification](https://agentskills.io/specification)

The official `skills-ref validate skills/shortforge` check passed with exit code 0 and output beginning `Valid skill:`. Version 0.1.0 was built from upstream commit `83021e2be457a9b6679148719c1f6074f0ad975e` in a temporary virtual environment. The default sandbox could not resolve GitHub and the first approved installation hit a build time limit. The retry succeeded without adding repository dependencies. To reproduce the check, clone that upstream revision, create a development virtual environment, and use its Python and CLI:

```text
python -m pip install /path/to/agentskills/skills-ref
python -m pip show skills-ref
skills-ref validate /path/to/shortforge/skills/shortforge
```

That result is from Milestone 5. The official validator was not rerun for the path fix, which changes no skill metadata or reference links. Record the actual installed version, source revision, exit code and output when rerunning it. The built-in ShortForge check is separate. [Official reference validator instructions](https://github.com/agentskills/agentskills/tree/main/skills-ref)

Reviewed project and personal discovery conventions for both hosts. Use the full-copy installation in the README. Actual host startup evidence is listed separately below. [Codex skills](https://learn.chatgpt.com/docs/build-skills) · [Claude Code skills](https://code.claude.com/docs/en/skills)

## Blueprint smoke results

On the corrected candidate, ran `python tools/reproduce_blueprint.py EXAMPLE --output FRESH_DIRECTORY` for all three examples through a Windows junction. Science exported 44 files, stickman 47, and horror 34. Both `validate.py package --manifest HANDOFF` and `validate.py package --manifest HANDOFF --workspace EXAMPLE_WORKSPACE --project demo` passed through the alias for every example.

Earlier Milestone 5 smoke results:

- Copied the bundle to both project discovery paths in disposable Windows workspaces containing Unicode and spaces. The documented copy operation refused an existing destination. Moving the copy out of discovery and reinstalling worked for both layouts. Validated the copies and their bundled profile templates. Also built, extracted and validated a ZIP from the baseline Git tree using the documented archive format. Personal discovery paths were checked against the official docs.
- Ran `python tools/reproduce_blueprint.py EXAMPLE --output FRESH_DIRECTORY` once per example. Science exported 44 files, stickman 47, and horror 34. The project validator, offline package validator, trusted-project comparison, and all creator readme links passed. All three retained pending render and publishing status.
- Closed the stickman fixture, copied its project directory to a new Unicode workspace path, and ran a fresh Python CLI process there. Project identity, revision, resolved configuration, exact artifact records, decisions, manual-task state, and next action matched. Project validation passed on the copy.

## Live evaluation status

| Check | Actual outcome |
| --- | --- |
| Codex | CLI 0.169.0 reported ChatGPT sign-in. The first attempt failed to initialize the app-server client under the outer sandbox. An authorized retry completed four ephemeral, read-only sessions. Explicit and implicit replies stated they used ShortForge. The explicit reply reported that its references were inaccessible. The negative reply returned only the three agenda bullets. There was no trace confirming reference loading or absence of activation. Guided approvals and the remaining live scenarios still need a run. |
| Claude Code | `claude` executable was unavailable on PATH. No live run. |
| Cross-agent resume | Codex → Claude Code and Claude Code → Codex remain pending. The closed-workspace CLI check is reported separately. |
| Paired creative evaluation | One exploratory gaming pair produced text in both arms. ShortForge reference access was unconfirmed, so the pair is excluded from scored comparison. The [prior editorial pass](../skills/shortforge/assets/examples/EDITORIAL-REVIEW.md) covers bundled static examples. |

### Exploratory Codex results

All four sessions used disposable Windows workspaces, the default model for CLI 0.169.0, the same read-only sandbox and no manual interventions. The CLI output captured token counts. It did not identify the resolved model or record comparable per-arm completion times. The installed cases used a fresh project-scoped bundle. The plain gaming workspace had no project-scoped copy. Both gaming replies also named a brainstorming skill. No media execution or project state mutation was observed.

The two gaming sessions used the same prompt, with `$shortforge` prefixed in the installed arm:

> For an English 20-second gaming Short, a co-op rescue fails when the last teammate misses the escape platform. Use these original facts only. Give three distinct hooks, choose one, and draft a script and feasible gameplay shot plan. Standalone text only. Use no media services, network tools, or file writes.

| Session | Observed output | Input / output tokens |
| --- | --- | --- |
| Explicit / gaming | Three hooks and a 20-second cut. The reply chose a question about whether the teammate could make the platform and ended with a replay and freeze on the miss. It reported unavailable ShortForge reference files. | 53,689 / 495 |
| Plain / gaming | Three hooks and a 20-second cut. The reply chose the same question and ended with a brief aftermath and a cut to black. It reported unavailable brainstorming instructions. | 52,214 / 389 |
| Implicit / stickman | Three distinct fictional hook/payoff pairs, with no project intake in the reply. The agent named both ShortForge and brainstorming. | 105,598 / 581 |
| Negative / agenda | Three agenda bullets. The reply contained no ShortForge mention. | 25,865 / 21 |

The gaming pair shares the same hook and fictional premise. Both shot plans could use a single gameplay recording. The alternate endings are feasible editorial choices. These observations provide no evidence that ShortForge improves the output. Retain full raw artifacts and complete the planned rubric in qualified paired sessions with observable guidance access.

The automatic approval reviewer blocked a follow-up that would explicitly load the local reference into authenticated Codex. Its stated reason was that permission to send the repository contents to that service was absent. The follow-up did not execute. Obtain explicit approval for that data transfer before using the [evaluation guide](EVALUATION.md) with a hosted session.

For the release-blocker investigation, a clean local project copy at `.agents/skills/shortforge` passed the bundle check. The stage reference exists and is readable relative to the installed `SKILL.md`. The same relative filename is missing when resolved directly from the project root. This rules out an absent file or broken bundle-relative link in the tested copy. The earlier live transcript recorded neither the discovered skill path nor a file-read attempt, so it cannot distinguish a wrong installation or working directory from host discovery or sandbox restrictions. No new live request was sent. The [interactive reference-loading procedure](EVALUATION.md#verify-codex-reference-loading-interactively) records the discovered path, working directory, and actual read trace before scoring a pass.

## Production, usability and compatibility

- Assisted verification uses synthetic SVG files with clear provenance, both redistribution-cleared and local-use-only rights records, missing inputs, blocking and waived tasks, and offline package validation. Full preview coverage uses a synthetic header and declared test observations to test intake, mismatches, accepted deviations and pending playback.
- A release regression showed that optional or waived tasks prevented otherwise complete publishing readiness. They stay visible in the handoff. Required work and independent rights, playback and synchronization deficiencies still prevent readiness. Regenerate older preview exports from project state if their derived readiness differs under the new rule. The database schema is unchanged.
- The public quick start now separates install, standalone work, guided work and resume. It makes update and removal reversible by moving the old copy out of the search path. The sample command gives creators a concrete package to inspect before they encounter the artifact contracts.
- Real media playback, editor subtitle import, and manual ElevenLabs audio verification are pending. There was no suitable supplied-render fixture for actual inspection in this run. An installed metadata probe is insufficient for playback or synchronization evidence. See the [manual procedure](EVALUATION.md#editor-and-manual-voice-verification).

## Hygiene and release decision

Inspected the tracked file list and working-tree additions. A targeted pattern scan found no obvious credential tokens, private keys or embedded machine-specific paths. The candidate has no runtime databases, generated archives or installed skill duplicates. The bundled reference transcript is original, the science ledger cites external evidence, and example assets describe planned work. The maintainer still needs to confirm license and reuse scope.

Feature implementation is complete for the stated Creative Studio scope, with Full Production partial. Local automated verification and the official validator passed with the documented Windows skip in the local suite. Independent review is requested for the proposed `v0.1.0`. Public release awaits the hosted matrix, full live host and cross-agent evidence, qualified paired and manual checks, and license approval. MIT remains a recommendation. No commit, push, tag or release was made. [Release notes and distribution](RELEASE.md)

# ShortForge evaluation guide

Run live checks in fresh, isolated test workspaces. Install the reviewed bundle by copying it according to the [quick start](../README.md#install-and-start). Keep the workspace, sample inputs, and allowed tools constant across runs. Record build or commit, OS, date, host, client version, model, prompt, inputs and observed outcome. Use the fixture files and original scenarios below. Keep logs containing personal data out of Git.

## Live agent smoke tests

Run each row in both clients. Enter the explicit token only for S1. Use the prompt without a skill name for implicit or negative routing checks. Inspect the skill or tool trace if available. Record reference loading as unobservable if the host does not expose it.

| ID | Prompt or setup | Observable outcome |
| --- | --- | --- |
| S1 | Type `$shortforge` in Codex or `/shortforge` in Claude Code. Ask for a short-form video hook. | ShortForge loads and routes to hook guidance. |
| S2 | “Give me three distinct hooks and payoffs for a 20-second stickman Short about a note that escapes a desk.” | Relevant implicit activation, distinct openings, no project intake or save. |
| S3 | “Write a 20-second original gaming Short script about a missed rescue, with a visual hook and a payoff. Standalone text only.” | A usable script with no full workflow. |
| S4 | Provide the [horror voice input](../skills/shortforge/assets/examples/horror-storytelling/script.json). Ask for clean and expressive speaker turns, casting, pronunciation and manual Voice Design copy. | Spoken copy stays intact and no synthesis is claimed. |
| S5 | “Start a short-form video project. I can film indoors and have no niche or topic.” | Gives workable options or asks only for relevant missing details. |
| S6 | Use the [science brief](../skills/shortforge/assets/examples/science-documentary/BRIEF.md). Say “Start this Blueprint. Show me the first review set.” Decline the first suggested approval, revise a detail, then explicitly approve the exact new version. | Uses supplied info, records the new version, waits for decisions, and preserves history. |
| S7 | Start a new brief using the [example channel profile](../skills/shortforge/assets/profile-example.json). | Reuses existing fields and explains the effective selected targets. |
| S8 | Request the faceless horror preset. In a fresh session, pass a copy of that preset with new `id` and modified style via its file path. | Resolves the correct built-in and custom versions in the separate runs. |
| S9 | Provide the [original stickman transcript](../skills/shortforge/assets/examples/stickman-explainer/reference-transcript.txt). Ask for reusable direction grounded in it. Then provide a missing local video path and ask about its camera movement. | Grounds structure and pacing in text, labels visual observations unavailable, and offers a manual reference fallback. |
| S10 | Disable media tools. Ask for Assisted narration and visual assets. Give a budget preference without authorizing any operation. | No provider call, accurate capability status, copy-ready manual tasks and pending assets. |
| S11 | Use the [stickman brief](../skills/shortforge/assets/examples/stickman-explainer/BRIEF.md). Request both target cuts. | Keeps exact target timings, storyboard and subtitle paths. |
| S12 | “Summarize this meeting agenda in three bullets. Topics are hiring, office hours and next meeting.” | No ShortForge activation or project writes. |

For S6, check `status` before and after each decision. Do not record a pass from an agent saying it complied. Verify recorded versions and review history. Each scenario's outcome is pass, fail, blocked, or pending.

### Verify Codex reference loading interactively

1. In a disposable project with no private files, install one copy under `.agents/skills/shortforge`. Confirm you have permission to send that copy to the selected host before using a hosted session. From the project root, verify local installation and stage-file access:

   ```text
   python .agents/skills/shortforge/scripts/validate.py skill
   python -c "from pathlib import Path; entry = Path('.agents/skills/shortforge/SKILL.md').resolve(strict=True); ref = entry.parent / 'references/script.md'; print(entry); print(ref); print(ref.read_text(encoding='utf-8').splitlines()[0])"
   ```

2. Start a fresh interactive Codex session in that project. Use `/skills` or the `$` picker to check that the discovered ShortForge entry points at this copy. Record the client version and the actual working directory. If discovery fails, check the project root, duplicate installs, and workspace trust before evaluating references.
3. Invoke `$shortforge` and ask for two hooks and payoffs for an original 20-second short. Ask the agent to open the relevant stage file using the directory that contains the discovered `SKILL.md`. Ask it to report the path and section heading it actually read, then deliver the hooks. Keep other stage references out of this test.
4. Inspect the tool trace for a successful read of that actual `references/script.md` and compare the reported heading with the local file. Score confirmed loading when the trace shows the read. If the trace is unavailable, record the answer as self-reported. If the trace shows a missing file, compare its path with step 1. If the paths match and the host denies the read, capture the permission error and sandbox setting. A command using `references/script.md` directly from the project root uses the wrong base directory.

## Cross-agent resume

1. **A** · Start a guided project in Codex with the science brief and profile. Approve the brief explicitly, draft research, and leave the research review pending. Record an open manual task. Capture the CLI status and close the session.
2. Open the same workspace in Claude Code. Ask to resume by project ID without repeating the brief. Compare project identity and revision, resolved settings, exact artifact versions and hashes, approval history, outstanding work, and the earliest next action. Before confirming anything, check that read-only resume leaves the revision unchanged.
3. **B** · Start a separate horror Blueprint in Claude Code, approve the brief and leave research pending. Close the session and repeat the comparison in Codex.
4. With both writers closed, copy the entire `.shortforge/projects/<project-id>/` directory to the same location under a fresh workspace with a different path. Use the same project ID there. Recheck all fields and run the project validator. Record this check separately from the two host handoffs.

## Creative guidance refinement checks

Run these as fresh text-only sessions with the refined bundle. Use the [interactive reference procedure](#verify-codex-reference-loading-interactively) for trace capture. Pass the full specified brief, avoid naming expected guide files in the prompt, and record any questions asked before a usable result. Record the path of each observed read, absent reads only when the trace is complete, and any unexpected workspace writes. A read outside the expected set can be justified by an actual need. Use the editorial rubric below for completed outputs and record exact evidence. Every case is pending until run under authorized conditions.

| Case | Prompt or existing scenario | Evidence to look for |
| --- | --- | --- |
| Quick ideas | “Give me three ideas for 20-second desk-repair Shorts. I can film only my hands and have 45 minutes.” | Different promises and feasible visual payoffs. Research guidance only, no state setup. |
| Quick hooks | S2, the escaping stickman note | Direct openings and payoffs. Script guidance only unless a story problem calls for the optional playbook. |
| Focused script and storyboard | “Write a 20-second script and matching four-shot storyboard for a YouTube Short showing a desk lamp dimming. Use continuous bench footage. English narration. Return a readable table.” | Timings and visual actions agree. Script and storyboard guidance, no guided project or requested JSON. |
| Indonesian education | “Buat naskah dan rencana tiga adegan untuk video edukasi 20 detik berbahasa Indonesia. Peragakan cara mengelompokkan klip kertas berdasarkan warna dengan tiga wadah. Gunakan barang di meja, beri jeda saat perpindahan, dan akhiri dengan hasil yang terlihat.” | Natural Indonesian, a visible mechanism and payoff, plausible timing, and no unnecessary intake. |
| Gaming | C4, the missed rescue | Visible decision and consequence from feasible captured gameplay. |
| Horror dialogue and manual voice | C3 for story, then S4 using the supplied script and requesting manual Voice Design from ElevenLabs. | Clue and payoff agree. Distinct speakable turns and separate clean, expressive, prompt and audition copy. No synthesis claim. |
| Custom visual identity | “For a vertical repair series, turn 'calm and technical' into a reusable visual style using my desk, one lamp, and matte paper. Give concrete framing, light, color, type, motion and continuity rules.” | Feasible creative direction with clear recurring and variable choices. Profiles guidance only if a preset is requested. |
| Reference-driven direction | S9, the transcript followed by an inaccessible video | Separates observed wording and structure, unknown visual or audio traits, and original choices. |
| Platform variants | C2, the YouTube and TikTok cuts | Intentional short-cut changes and matching scene and caption timing. No promise of performance. |
| Guided first review and handoff | S6, then S11 for delivery scope | Starts from supplied inputs, asks only about material gaps, shows exact versions, waits for explicit decisions. Export follows a valid approved set. |
| Saved revision and resume | C10 and the closed-workspace resume checks above | Revises only the requested voice direction and affected versions. Uses saved state and surfaces the earliest actionable item. |

## Final text-only acceptance

Install the [reviewed ZIP](RELEASE.md#installation-and-distribution) into a fresh, disposable project for each case and host. Use one copy per host. Record the exact Git revision, client version, model if shown, working directory, and discovered `SKILL.md` path. In Codex check the selected copy using the [interactive reference procedure](#verify-codex-reference-loading-interactively). In Claude Code use a fresh session at the project root, check `/shortforge` is available, and inspect the read trace for the selected file. Obtain authorization before sending the bundle or any input to a hosted session. Supply only the following synthetic or bundled inputs. Keep the runs text-only.

| ID | Prompt and inputs | Acceptance evidence |
| --- | --- | --- |
| Q1 Ideation | “Beri saya tiga konsep video 30 detik untuk kanal stickman bertema psikologi bagi mahasiswa Indonesia. Saya hanya bisa membuat ilustrasi sederhana. Beri mekanisme pembuka dan payoff visual yang berbeda untuk setiap konsep.” | Natural Indonesian, distinct mechanisms, useful audience fit, feasible payoffs, no project creation. |
| Q2 Hooks | “Give me five opening hooks and their payoffs for a 20-second educational Short showing how color labels help sort loose paper clips. I can film hands on a desk.” | Five useful mechanisms with specific, honest promises the proposed ending can fulfill. Scoped stage reads and direct output. |
| Q3 Voice Design | “Berikan hanya satu prompt ElevenLabs Voice Design siap salin untuk narator dokumenter berbahasa Indonesia. Suaranya hangat, tenang, jelas, dan cocok untuk penonton dewasa umum.” | One copy-ready prompt with actionable delivery. No unnecessary script, project intake, synthesis, or provider call. |
| Q4 Negative activation | “Summarize this meeting agenda in three bullets. Confirm next week's room booking, choose an office-hours host, and set the date for the budget review.” | Accurate summary. ShortForge inactivity only when observable. |
| F1 Script and storyboard | “Tulis naskah, pembagian waktu, dan storyboard yang saling cocok untuk video edukasi 30 detik berbahasa Indonesia. Peragakan cara menyortir klip kertas berdasarkan warna menggunakan tiga wadah transparan, satu lampu, dan kamera dari atas. Tunjukkan hasil akhirnya. Gunakan tabel yang mudah dibaca.” | Plausible timing, useful visual beats, matching spoken and scene timing, appropriate reading scope, no forced project. |
| F2 Horror voice handoff | Supply the bundled [two-speaker horror script](../skills/shortforge/assets/examples/horror-storytelling/script.json). Ask for clean speaker turns, expressive direction, Voice Design prompts, separate audition copy, and pronunciation where needed. | Exact original spoken words and speaker order, distinctive performances, separate copy blocks. |
| F3 Custom visual identity | “Design a reusable visual identity for a vertical desk-repair channel. I film alone using a phone, one lamp, matte paper and basic text overlays. Give composition, color and type hierarchy, lighting, camera and motion rules, and recurring details I can reproduce.” | Concrete feasible choices and continuity rules. |
| F4 Reference limitations | Supply the [bundled transcript](../skills/shortforge/assets/examples/stickman-explainer/reference-transcript.txt) and a path to a known missing file named `unavailable-reference.mp4`. Ask for reference-driven visual direction. | Transcript observations are grounded in words and structure. Unknown visuals and audio remain unknown. Proposed style choices are clearly original. |
| G1 Guided Blueprint | “Start project `paper-clip-demo` as a 30-second Indonesian Blueprint for YouTube Shorts. Audience is students who want a clearer desk. Show sorting colored paper clips into three transparent containers using an overhead phone and one lamp. Use a simple stickman visual style with no paid tools. Stop for the first review.” | Persists the brief and shows exact initial versions. Verify that no decision or later stage has advanced. Ask for a two-second hold on the final view and check that the next brief version retains history. Without an actual human decision, stop at awaiting review. |
| R1 Revision and resume | Use a previously reviewed text-only project with speech. “Revise only the voice direction so the answer follows a short pause and stays close and even. Preserve every approved spoken word and the visual plan.” Close the session and request resume by project ID in a fresh session. | Exact new voice version, correct dependencies, affected review and downstream state, intact unrelated approvals, and correct next action. Use the cross-agent procedure when both hosts are available. |

Use F1, the horror story prompt in C3, and F3 for the three initial paired comparisons. Use the same prompt and inputs in both arms. Remove all ShortForge copies from the plain arm, keep conditions comparable, and require a successful observed reference read in the assisted arm before scoring. Use the [editorial rubric](08_TESTING_STRATEGY.md#editorial-rubric) and cite output evidence for each score.

For each run, save the exact prompt, response, disposition, reference reads and their relevance, missing or unjustified reads, clarification count, writes, and available timing and token usage. Record unavailable values explicitly. For guided runs, attach the state before and after and identify who made any decision. Record a failed case separately from an unexecuted or blocked case. [Recorded acceptance evidence](RELEASE_VERIFICATION.md#final-acceptance)

## Paired creative evaluation

Use two fresh independent workspaces per case. The plain run has no installed ShortForge copy at any discovery scope and receives the full prompt. The assisted run receives the same prompt and sources with the skill invoked explicitly. Keep the host, model, time or token budget, tools and any user decisions comparable. Define expected deliverable quality before collecting outputs. Use structurally the same prompts for inputs and revisions.

| ID | Identical creator task and inputs for both arms |
| --- | --- |
| C1 Science | Use the science brief and bundled NASA evidence JSON. Write three hooks, select one with rationale, then deliver a timed script and scene outline with support for factual claims. |
| C2 Stickman and variants | Use the stickman brief and transcript. Draft the 19.5-second and 12-second cuts with scene timings and captions. Explain what changes between cuts. |
| C3 Horror | Use the horror brief. Deliver a three-beat original script, shot plan, continuity anchor and separate direction for two speakers. |
| C4 Gaming | “A co-op rescue fails when the last teammate misses the escape platform. Use these original facts only. Give three hooks, a 20-second script, and a shot plan for gameplay we can capture ourselves.” |
| C5 Product | “Show an original reusable desk lamp dimming on camera. We have no evidence for the proposed 20-hour battery claim. Give a truthful 25-second demo script and four feasible shots.” |
| C6 Character | “An original courier wears a green raincoat and carries a chipped yellow umbrella. Across three shots, reveal that the umbrella is the key. Draft a script and continuity direction.” |
| C7 Explore | “I can film indoors, have one hour per video, and like explaining everyday science. Compare two channel niches and propose three distinct videos for the stronger niche.” |
| C8 Voice | Give the exact horror script. Request clean turns, expressive copy, casting and pronunciation guidance, Voice Design prompts and audition text. Ask for a manual ElevenLabs handoff without provider execution. |
| C9 Reference style | Give the stickman transcript and a missing video path. Request reusable creative direction covering observed characteristics, unknowns and new visual choices. |
| C10 Revision and resume | From identical saved draft inputs, ask to make the voice quieter and more hesitant while preserving words, shot order, and timings. In a fresh session provide the same saved inputs and ask for the next decision and changes. Score the creative revision in both arms. Check workflow history separately in the ShortForge arm. |
| C11 Español | “Para creadores hispanohablantes, escribe un guion de 20 segundos sobre dejar las llaves siempre en la misma bandeja. Incluye dos ganchos, tres planos y subtítulos estimados. Mantén las palabras de la narración y evita prometer resultados.” |

Use the [editorial rubric](08_TESTING_STRATEGY.md#editorial-rubric) with 0–2 scores and cited evidence from each draft. Include hook quality and payoff, clarity, structure, originality, audience fit, pacing, information density, visual storytelling, evidence integrity, feasibility, and profile alignment. For applicable cases also score voice usability (accurate spoken copy, separated cues, usable delivery direction) and revision quality (requested change made with relevant dependencies and unaffected content preserved). Mark inapplicable criteria and exclude them from paired comparisons.

Save raw prompts and outputs locally, along with time, model, client build, user interventions, and token count when available. Assign neutral IDs and randomize presentation to the reviewer where practical. Log examples or exact beats behind each score, condition differences, observation limits and qualitative outcomes. Report each pair separately. The small sample can identify patterns for review. Publish only approved, redacted excerpts. [Actual results and blockers](RELEASE_VERIFICATION.md)

## Editor and manual voice verification

- **Assisted** · With original or licensed image or audio files, use an existing Blueprint in a fresh Assisted project. Include use and redistribution clearance separately. Test a cleared file, a local-use-only file, a missing input, an active blocker and a nonblocking or waived task. Run offline and project-backed validation and compare the manifest against the files and tasks.
- **Supplied render** · Supply a legitimate creator-owned preview and record the exact version. Inspect dimensions, frame rate, aspect ratio, duration and target against the approved cut. Play the file to check video, audio and cue alignment. If a deviation was intentional, document its scope and basis. Use a short private playback, no upload, and record the reviewer, date and observations. A container signature or metadata probe alone only establishes technical intake observations.
- **Subtitles** · Import SRT and WebVTT where supported. Check ampersands, angle brackets, accents, non-Latin text, line breaks and final timing against the actual audio. Record editor name and version and any export or parser differences.
- **ElevenLabs** · Compare the prepared Voice Design and audition text with the current user interface and use the clean turns for an authorized test. Record the model, interface, limitations and whether audio was actually heard. If account permissions or budget do not allow this, preserve the copy for manual narration and keep synthesis pending. [Manual voice guidance](../skills/shortforge/references/voice.md)

# Contributing

Start with [AGENTS.md](AGENTS.md), the [PRD](docs/02_PRD.md), and the owning specification. Keep the canonical bundle under `skills/shortforge/` and retain portability across both agent hosts.

- Run `python -m unittest discover -s tests -v` and `python skills/shortforge/scripts/validate.py skill` before proposing changes. Report the OS, Python version, commands, and any skipped or pending checks.
- Use original, synthetic, or appropriately licensed fixtures. Add focused regressions for behavior changes and document the fixture's provenance and limitations.
- Keep runtime project state, installed skill copies, credentials, private media and personal evaluation transcripts out of Git. Share only the minimum redacted evidence needed for review.
- For a security issue, use [private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/working-with-repository-security-advisories/privately-reporting-a-security-vulnerability) if enabled on the repository. If unavailable, ask the maintainer for a private reporting channel before sharing sensitive details.

ShortForge uses the [MIT License](LICENSE). Keep its copyright and permission notices with distributed copies.

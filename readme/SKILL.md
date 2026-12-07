---
name: readme
description: Create, update, audit or migrate README.md files to one fixed standard (layered spine, two voice profiles, generated facts, lint). Use for any README task in any repo, and whenever a code change alters documented commands, config, structure or status.
---

# readme

One README standard for every repo. Same sections, same order, same rules. Two voice profiles: `studio` (passion projects) and `company` (work). Facts are generated or verified, never guessed.

## Modes

| Mode | Use when | Result |
|---|---|---|
| `init` | Repo has no standard yet | Facts file, scripts copied to `scripts/readme/`, README from template, rule block in `AGENTS.md`, CI workflow |
| `create` | New repo or empty README | README built from repo evidence |
| `update` | Code change touched documented behaviour | Only affected sections edited |
| `audit` | Check an existing README | Lint report plus persona test, no edits |
| `migrate` | README exists in another shape | Section map first, then rewrite into the spine |

If the mode is unclear, run `audit`.

## Workflow (every mode)

1. **Collect evidence before writing.** Read: manifest files (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile`), top-level tree, CI workflows, `LICENSE`, existing `docs/`, `AGENTS.md`, `CLAUDE.md`, current `README.md`. Do not write from memory or from guesses.
2. **Resolve facts.** Read `docs/repo-facts.json`. If missing, create it from `assets/repo-facts.example.json` and fill what the evidence proves. Ask the owner only for what the evidence cannot show: profile (`studio` or `company`), stage, ledger entries, contact, AI disclosure.
3. **Pick the type module** from `references/modules.md`. Include only the sections the type requires, plus optional ones that apply. Omit the rest. Never rename or reorder sections.
4. **Write to the voice profile** in `references/voice.md`. Read it fully before drafting.
5. **Generate, do not type, anything that drifts:** ledger, stage line, version. Use `python scripts/readme/readme_gen.py`.
6. **Verify.**
   - `python scripts/readme/readme_gen.py --check`
   - `python scripts/readme/readme_lint.py --strict`
   - `python scripts/readme/readme_verify.py` (lists commands tagged `verify`; add `--run` in CI or a clean checkout)
   - Persona test from `references/persona-test.md`.
   Zero errors required. Fix warnings or justify them with `<!-- readme-lint-ignore: rule -->` plus a reason in the commit.
7. **Report** in two lines: what changed, what still needs the owner.

## Hard rules

- The README says only what the repo can prove. Every command, path, version, count and claim is checked, generated or removed. Unknown means omit or ask.
- Owner approval is required before changing `What it is`, the status ledger, or `Position`. Propose the new text; do not apply it.
- Edit generated blocks only through `readme_gen.py`.
- Write as if the repo becomes public tomorrow. No internal approvals, vendor negotiations, secrets, personal emails, or private hostnames.
- Relative links for files in the repo. Absolute URLs only for external sites and badges.
- Edits to `AGENTS.md` and `CLAUDE.md` are shown as a diff before they are written. Never silent.
- **Non-destructive by default.**
  - The only existing file the skill may rewrite is `README.md`, and only after the owner approves the section map. Before rewriting, confirm the working tree is clean or the old README is committed, so `git diff` shows exactly what changed.
  - `AGENTS.md` and `CLAUDE.md`: insert or replace only the text between `<!-- readme-system:start -->` and `<!-- readme-system:end -->`. Every other line stays byte for byte. If the block is missing, append it at the end. In `CLAUDE.md`, add an `@AGENTS.md` import only if one is absent and `AGENTS.md` exists. Never rewrite, reorder, summarise or delete existing rules.
  - Content moved out of the README goes into a new file under `docs/`. If a file with that name exists, do not overwrite it: ask, then append under a new heading or pick another name. Never delete or rename existing docs.
  - Existing `scripts/`, workflow and config files are never overwritten. If `scripts/readme/` or `.github/workflows/readme.yml` already exists, show a diff and ask.
  - After any write, run `git diff --stat` and report every file touched.
- When the owner edits a draft for voice, offer to append the before and after pair to `references/voice-calibration.md`. That file is how the voice becomes theirs.

## Files

- `references/standard.md`: spine, layers, size limits, generated blocks.
- `references/voice.md`: both voice profiles, banned patterns, before and after examples.
- `references/modules.md`: required sections per repo type, minimal mode.
- `references/facts.md`: facts file fields.
- `references/lint-rules.md`: every lint rule and how to silence a false positive.
- `references/persona-test.md`: the cold-read test.
- `references/voice-calibration.md`: owner edits, newest first.
- `assets/README.template.md`, `assets/agents-block.md`, `assets/readme-ci.yml`, `assets/repo-facts.example.json`, `assets/example/` (a worked example that passes lint).
- `scripts/readme_lint.py`, `scripts/readme_gen.py`, `scripts/readme_verify.py`: Python 3.9+, standard library only. `init` copies them into the repo so CI and other contributors do not need this skill.

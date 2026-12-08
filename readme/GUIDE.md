# Rollout guide

Do the steps in order. Each step has a check. Do not move on until the check passes.

## Step 0. Install the skill

Install it as a plugin or copy the `readme` folder into your skills directory; both are shown in the repository README. Check: asking "run readme audit" in any repo starts the skill.

## Step 1. Pilot on one repo

Pick one small repo, not your most important one. A tiny one shows you the standard without noise.

Check: you can describe what the repo's README should say in one minute.

## Step 2. Run `init`

Ask: "readme init, profile studio" (or `company`). The skill will:

1. Read the repo and propose a type from `references/modules.md`.
2. Preview `readme_init.py`: the files it would create and the diff for `AGENTS.md` and `CLAUDE.md`.
3. After you approve, apply it: `docs/repo-facts.json`, scripts in `scripts/readme/`, the CI workflow and the rule block.
4. Ask you for stage, ledger entries, contact and an AI disclosure line.

Check: `python scripts/readme/readme_lint.py --summary` runs and lists what is still missing.

## Step 3. Create or migrate the README

New repo: "readme create". Existing README: "readme migrate". Migrate shows a section map first (old section to new section, and what moves to `docs/`). Approve the map before it rewrites.

Check: `readme_gen.py --check` and `readme_lint.py` both exit 0. Then look at `--strict` for style advice.

## Step 4. Fix voice with your own edits

Read the draft. Change anything that does not sound like you. Tell the skill to log the edit. Those pairs go to `~/.claude/readme-voice.md`, which survives skill updates and overrides the profile rules on the next draft.

Check: after three READMEs you stop editing the same things.

## Step 5. Run the persona test

"readme audit" runs the persona test from `references/persona-test.md`. Best result comes from a fresh session or a person who has not seen the repo.

Check: every applicable persona passes.

## Step 6. Turn on CI

Commit the workflow. If your README commands need a toolchain, add its setup step first. Open a pull request that removes a documented command and confirm CI fails until the README is updated.

Check: a deliberate mistake (a link to a file that does not exist) makes CI fail.

## Step 7. Roll out to the rest

Order: work repos first (company profile), then passion repos (studio profile). For each: `init`, `migrate`, persona test, CI.

For monorepos, do the root README as a router first, then each package. `--all` checks every README that starts with the standard marker; each has its own `docs/repo-facts.json`.

## Step 8. Keep it healthy

- Change facts first, then run `readme_gen.py`.
- When an agent proposes a change to What it is, the ledger or Position, you approve it. That is the rule that keeps the README yours.
- Once a quarter: run `readme audit` on every repo and bump `verified_on` only when the ledger was actually re-checked.
- When the skill's scripts change, run `readme_init.py ... --upgrade` to preview and update each repo's copies.
- When the standard changes, bump `STANDARD` in `readme_common.py` and the marker.

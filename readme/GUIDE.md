# Rollout guide

Do the steps in order. Each step has a check. Do not move on until the check passes.

## Step 0. Install the skill

Add `readme.skill` as a skill, or unzip the `readme` folder into your skills directory. Check: asking "run readme audit" in any repo starts the skill.

## Step 1. Pilot on one repo

Pick one small repo, not Cleared or the brand repo yet. A tiny one shows you the standard without noise.

Check: you can describe what the repo's README should say in one minute.

## Step 2. Run `init`

Ask: "readme init, profile studio" (or `company`). The skill will:

1. Read the repo and propose a type from `references/modules.md`.
2. Create `docs/repo-facts.json` and ask you for stage, ledger entries, contact and an AI disclosure line.
3. Copy the three scripts to `scripts/readme/`.
4. Show you a diff for the rule block in `AGENTS.md` (and the `CLAUDE.md` import), then apply it after you approve.
5. Add the CI workflow.

Check: `python scripts/readme/readme_lint.py --no-fs --summary` runs.

## Step 3. Create or migrate the README

New repo: "readme create". Existing README: "readme migrate". Migrate shows a section map first (old section to new section, and what moves to `docs/`). Approve the map before it rewrites.

Check: `readme_gen.py --check` and `readme_lint.py --strict` both exit 0.

## Step 4. Fix voice with your own edits

Read the draft. Change anything that does not sound like you. Tell the skill to log the edit. Those pairs go to `references/voice-calibration.md` and override the profile rules on the next draft.

Check: after three READMEs you stop editing the same things.

## Step 5. Run the persona test

"readme audit" runs the persona test from `references/persona-test.md`. Best result comes from a fresh session or a person who has not seen the repo.

Check: every applicable persona passes.

## Step 6. Turn on CI

Commit the workflow. Open a pull request that changes a documented command and confirm CI fails until the README is updated.

Check: a deliberate mistake (add an em dash) makes CI fail.

## Step 7. Roll out to the rest

Order: work repos first (company profile), then passion repos (studio profile). For each: `init`, `migrate`, persona test, CI.

For monorepos, do the root README as a router first, then each package.

## Step 8. Keep it healthy

- Change facts first, then run `readme_gen.py`.
- When an agent proposes a change to What it is, the ledger or Position, you approve it. That is the rule that keeps the README yours.
- Once a quarter: run `readme audit` on every repo and bump `verified_on` only when the ledger was actually re-checked.
- When the standard changes, bump `STANDARD` in the scripts and the marker, and let the skill upgrade each repo by diff.

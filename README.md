<!-- readme-standard: 1.0 -->
# readme-ultra-pro-max-skill

A Claude skill that writes, updates and checks README.md files against one fixed standard, so every project you own reads the same way.

Start here: [What it is](#what-it-is) for everyone, [Quick start](#quick-start) to install it, [Usage](#usage) for the commands, [How it works](#how-it-works) for the design.

## What it is

The skill gives Claude one README format to use for every project, plus a checker that fails when a README breaks the format. I built it to keep the READMEs of my passion projects and my work projects consistent, so a person with no technical background and an engineer can both find what they need. It reads the project before it writes and does not state anything the project cannot show. Built by one developer with Claude. The skill instructs agents to follow the same standard it defines.

## Status

<!-- generated:status start -->
**Stage:** alpha. The standard and the scripts are tested on a worked example. The skill itself has not been run end to end in Claude Code yet. Last verified: 2026-12-08.
<!-- generated:status end -->

<!-- generated:ledger start -->
| Works today | Not yet | Will not do |
| --- | --- | --- |
| Lint script with about 40 rules, tested on a passing example, a deliberately bad README and two real READMEs | End-to-end runs of the five modes (init, create, update, audit, migrate) on a real project | Judge whether a README claim is true |
| Generator that fills the status, ledger and version blocks from a facts file, with a check mode for CI | Windows testing | Run commands that are not tagged verify |
| Verify script that runs only the code blocks tagged verify | Comparison across Haiku, Sonnet and Opus | Change any file other than README.md without showing a diff first |
| Worked example that passes with 0 errors and 0 warnings | Voice profiles calibrated against the owner's own edits |  |
| Two voice profiles (studio and company) and 11 repository types |  |  |
<!-- generated:ledger end -->

## Quick start

Requires Claude Code (or Claude with skills enabled) and Python 3.9 or newer.

```bash
git clone https://github.com/atriganguly/readme-ultra-pro-max-skill
mkdir -p ~/.claude/skills
cp -r readme-ultra-pro-max-skill/readme ~/.claude/skills/readme
```

Open any project in Claude Code, start a new session and ask: `Use the readme skill. Mode: audit.`

## Usage

| Mode | Use it when | Prompt |
| --- | --- | --- |
| `init` | A project has no standard yet | `Use the readme skill. Mode: init, profile: company.` |
| `create` | The project has no README | `Use the readme skill. Mode: create.` |
| `migrate` | A README exists in another shape | `Use the readme skill. Mode: migrate.` |
| `update` | A code change affected documented behaviour | `Use the readme skill. Mode: update.` |
| `audit` | You want a report and no edits | `Use the readme skill. Mode: audit.` |

Use profile `studio` for passion projects and `company` for work. After `init`, the scripts live in the project and run without the skill:

```bash
python3 scripts/readme/readme_lint.py --strict
python3 scripts/readme/readme_gen.py --check
python3 scripts/readme/readme_verify.py --run
```

The full step-by-step rollout is in [readme/GUIDE.md](readme/GUIDE.md).

## How it works

The standard fixes the section names and their order. Facts that go stale (stage, ledger, version) live in one facts file and are generated into the README. A lint script checks structure, wording, links, commands and dates, and CI runs it on every pull request. Details are in [readme/references/standard.md](readme/references/standard.md).

## Repo map

```text
readme/            the skill folder to install
  SKILL.md         instructions Claude follows
  GUIDE.md         step-by-step rollout
  references/      standard, voice, types, lint rules, persona test
  assets/          README template, rule block, CI workflow, worked example
  scripts/         lint, generator and verify scripts (Python, standard library only)
docs/              this project's own facts file
LICENSE            MIT licence
```

## Docs

| Doc | For |
| --- | --- |
| [readme/GUIDE.md](readme/GUIDE.md) | Rolling the skill out across projects |
| [readme/references/standard.md](readme/references/standard.md) | The README standard |
| [readme/references/voice.md](readme/references/voice.md) | Studio and company voice rules |
| [readme/references/modules.md](readme/references/modules.md) | Required sections per project type |
| [readme/references/lint-rules.md](readme/references/lint-rules.md) | Every lint rule |
| [readme/references/persona-test.md](readme/references/persona-test.md) | The cold-read test |

## Licence

MIT. See [LICENSE](LICENSE).

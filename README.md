<!-- readme-standard: 1.0 -->
# readme-ultra-pro-max-skill

A Claude skill that writes, updates and checks README.md files against one fixed standard, so every project you own reads the same way.

[![ci](https://github.com/atriganguly/readme-ultra-pro-max-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/atriganguly/readme-ultra-pro-max-skill/actions/workflows/ci.yml)

Start here: [What it is](#what-it-is) for everyone, [Quick start](#quick-start) to install it, [Usage](#usage) for the commands, [How it works](#how-it-works) for the design, [For agents](#for-agents) for AI agents.

## What it is

A README is the front page of a project, and most of them slowly stop being true. This skill gives Claude one layout to use for every project, plus a checker that fails when a front page points at something that is not there. I built it so that my side projects and my work projects read the same way, whether the reader writes software or has never seen a line of it. You are reading its output: this page follows the standard and is checked by the same tool. Built by one developer with Claude.

## Status

<!-- generated:status start -->
**Stage:** alpha. The scripts are covered by automated tests; Claude has not yet run every mode on an outside project. Last verified: 2026-12-08.
<!-- generated:status end -->

<!-- generated:ledger start -->
| Works today | Not yet | Will not do |
| --- | --- | --- |
| Fails a README with broken structure, links, commands or a leaked key | Claude running all five modes on an outside project | Judge whether a claim is true beyond checking that its evidence exists |
| Gives wording advice that blocks only in strict mode | A confirmed run on Linux and macOS | Run commands that are not tagged verify |
| Fills status, ledger and version blocks and keeps your line endings | A plugin install tried on a clean machine | Replace your existing files during setup without showing you first |
| Runs the README commands you tag, in bash or PowerShell | Voice profiles calibrated against the owner's own edits |  |
| Previews project setup and keeps your existing files | Comparison across Claude models |  |
| Ships a small photo tool as a worked example |  |  |
<!-- generated:ledger end -->

Current plugin version: <!-- generated:version start -->0.2.0<!-- generated:version end -->.

## Quick start

Requires Claude Code, and Python 3.9 or newer for the scripts.

Install it as a plugin, from inside Claude Code:

```text
/plugin marketplace add atriganguly/readme-ultra-pro-max-skill
/plugin install readme@readme-ultra-pro-max
```

Or copy the skill folder by hand. On macOS or Linux:

```bash
git clone https://github.com/atriganguly/readme-ultra-pro-max-skill
mkdir -p ~/.claude/skills/readme
cp -R readme-ultra-pro-max-skill/readme/. ~/.claude/skills/readme/
```

On Windows, in PowerShell:

```powershell
git clone https://github.com/atriganguly/readme-ultra-pro-max-skill
New-Item -ItemType Directory -Force "$HOME\.claude\skills\readme"
Copy-Item -Recurse -Force readme-ultra-pro-max-skill\readme\* "$HOME\.claude\skills\readme"
```

Then open any project, start a new session and ask: `Use the readme skill. Mode: audit.` An audit changes no files.

To try the checker without installing anything, run this from the cloned folder:

```bash verify
python readme/scripts/readme_lint.py readme/assets/example/README.md
```

The last line of the output reports 0 errors. On macOS or Linux without a `python` command, type `python3`.

## Usage

### Ask Claude

| Mode | Use it when | Prompt |
| --- | --- | --- |
| `audit` | You want a report and no edits | `Use the readme skill. Mode: audit.` |
| `init` | A project has no standard yet | `Use the readme skill. Mode: init, profile: company.` |
| `create` | The project has no README | `Use the readme skill. Mode: create.` |
| `migrate` | A README exists in another shape | `Use the readme skill. Mode: migrate.` |
| `update` | A code change affected documented behaviour | `Use the readme skill. Mode: update.` |

Use profile `studio` for passion projects and `company` for work. The step-by-step rollout is in [readme/GUIDE.md](readme/GUIDE.md).

### Run the scripts

After `init`, the scripts live inside your project and run without the skill:

```bash
python scripts/readme/readme_lint.py
python scripts/readme/readme_gen.py --check
python scripts/readme/readme_verify.py --run
```

Here is the checker on a copy of the worked example with a missing command, a broken link and a sales word planted in it:

```text
README.md:31: error [command] script 'build' not found in any package.json
README.md:63: warn [banned-word] marketing wording 'seamlessly'
README.md:63: error [dead-link] relative link target 'docs/DESIGN.md' does not exist
README.md: 83 lines, 2 errors, 1 warnings
```

Errors stop your build. Warnings are advice unless you add `--strict`.

| Exit code | Meaning |
| --- | --- |
| 0 | Passed |
| 1 | The check found a problem |
| 2 | An input file is missing or unreadable |

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `no facts file` on a project you have not set up | Add `--allow-no-facts`, or run the `init` mode |
| `python` opens the Microsoft Store | Install Python from python.org, or run `py` in place of `python` |
| `verify --run` finds no bash on Windows | Install Git for Windows, or tag a `powershell` block instead |
| The checker flags a line that is right | Add `<!-- readme-lint-ignore: rule-name -->` above it and say why in the commit |

## How it works

The standard fixes the section names and their order. Statements that go stale (stage, what works, version) live in one facts file and are generated into the README, and each "Works today" line names the file that backs it. A checker reads the README the way a renderer does, so wording rules skip code and comments while the key scan reads every line. A workflow runs the checks on each pull request. The full rules are in [readme/references/standard.md](readme/references/standard.md).

A finished example, with a working tool behind it, is in [readme/assets/example](readme/assets/example/README.md).

## Repo map

```text
readme/            the skill folder
  SKILL.md         instructions Claude follows
  GUIDE.md         step-by-step rollout
  references/      standard, voice, types, facts, lint rules, persona test
  assets/          README template, rule block, CI workflow, worked example
  scripts/         setup, lint, generator and verify scripts
tests/             tests for the scripts
docs/              this project's own facts file
.claude-plugin/    plugin and marketplace manifests
.github/           the CI workflow for this repository
LICENSE            MIT licence
```

## For agents

Canonical rules are in [AGENTS.md](AGENTS.md).

| Task | Command |
| --- | --- |
| Test | `python -m unittest discover -s tests` |
| Lint this README | `python readme/scripts/readme_lint.py` |
| Check generated blocks | `python readme/scripts/readme_gen.py --check` |

Update this README when documented behaviour changes.

## Develop

There is nothing to install: the scripts and tests use the Python standard library. The worked example also needs Node 20 or newer.

```bash verify
python -m unittest discover -s tests
```

## Docs

| Doc | For |
| --- | --- |
| [readme/GUIDE.md](readme/GUIDE.md) | Rolling the skill out across projects |
| [readme/references/standard.md](readme/references/standard.md) | The README standard |
| [readme/references/modules.md](readme/references/modules.md) | Required sections per project type |
| [readme/references/facts.md](readme/references/facts.md) | Every field of the facts file |
| [readme/references/voice.md](readme/references/voice.md) | Studio and company voice rules |
| [readme/references/lint-rules.md](readme/references/lint-rules.md) | Every lint rule |
| [readme/references/persona-test.md](readme/references/persona-test.md) | The cold-read test |

## Contributing and security

Contribution rules: [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities as described in [SECURITY.md](SECURITY.md).

## Licence

MIT. See [LICENSE](LICENSE).

# Lint rules

`python scripts/readme/readme_lint.py [--strict] [--all] [--no-fs] [--allow-no-facts] [--summary] [--json]`

- **Errors fail the run.** They cover structure, facts, secrets, links, commands and evidence.
- **Warnings are advice.** They cover wording and style. `--strict` makes them fail too.
- `--all` lints the root README and every nested `README.md` that starts with the standard marker.
- `--no-fs` skips file, link-target and command checks, so a README can be read without its repo.
- `--allow-no-facts` audits a repo that has no facts file yet.

Exit codes: `0` pass, `1` findings, `2` the input could not be read.

Silence a false positive on the same line or the line above, and give the reason in the commit message:

```
<!-- readme-lint-ignore: rule-name -->
```

`<!-- readme-lint-ignore-file: rule-name -->` silences a rule for the whole file.

Wording rules read prose only: inline code, code blocks, comments and link targets are skipped. The secret check reads every line, including comments and code.

## Errors

| Rule | What it checks |
|---|---|
| `facts` | The facts file exists, parses, and has every required field with an allowed value (an unknown key is a warning) |
| `marker` | `<!-- readme-standard: 1.0 -->` is the first line and matches the facts `standard` |
| `h1` | One plain Markdown H1 containing the facts `name` |
| `heading` | Every H2 is in the spine and appears once |
| `heading-order` | H2s appear in spine order |
| `missing-section` | Sections the repo `type` requires exist |
| `generated` | Generated blocks are balanced and have known names |
| `ledger`, `status-block` | The generated `ledger` and `status` blocks sit inside Status |
| `evidence` | Every evidence path named in the ledger exists |
| `one-liner` | Facts `one_liner` appears verbatim under the H1 |
| `licence` | Licence section states the facts SPDX id |
| `licence-file` | The LICENSE file text agrees with the facts SPDX id (missing file is a warning) |
| `secret` | Token and key patterns |
| `placeholder` | `{{fill: ...}}`, `TODO`, `TBD`, `FIXME` left in |
| `fence`, `comment` | A code fence or HTML comment is never closed |
| `anchor`, `dead-link` | Anchors resolve and relative links exist |
| `command` | `npm`, `pnpm`, `yarn`, `bun` scripts and `make` targets named in shell blocks exist |
| `length` | Total length (warning first, then error) |

## Warnings

| Rule | What it checks |
|---|---|
| `em-dash` | Em dash or spaced en dash |
| `emoji` | Emoji or pictograph |
| `banned-word` | Marketing wording (`BANNED` in the script) |
| `weak-word` | Vague wording (`WEAK`) |
| `opener` | "Whether you are", "Welcome to", "Let's", a sentence starting "Imagine" or "Ready to" |
| `negative-parallelism` | "not just", "X, not Y" used as a slogan |
| `staccato` | Three or more very short sentences in a row |
| `rhetorical-question`, `exclamation` | Questions and exclamation marks in prose |
| `absolute-claim` | "always", "never", "zero", "100%" and similar with no evidence word on the line |
| `dot-chain` | `·` used as prose, or more than one line of `·` separated links |
| `bold-lead-in` | More than half the bullets in a section start with a bold label |
| `voice` | First person: anywhere in `company`, outside What it is and Position in `studio` |
| `locale` | Spelling of the other locale, including the Licence heading |
| `jargon` | Technical terms in What it is, unless listed in `jargon_allow` |
| `heading-length`, `anchor-length` | Headings over 4 words, anchors over 40 characters |
| `extra-section` | A `minimal` README with sections beyond its set |
| `tagline`, `ai-disclosure` | Facts text that should appear verbatim and does not |
| `stale-status` | `verified_on` is older than `limits.verified_days` (default 120) |
| `no-evidence` | A `ledger.works` entry with no evidence path |
| `stale-date` | A past date on a line that reads as future |
| `dated-fact` | A hardcoded date outside a generated block |
| `hardcoded-version` | A full version number outside Compatibility and generated blocks |
| `leak`, `personal-email` | Private IPs, internal-only wording, personal mail domains (`contact.allow_personal` allows) |
| `render-safety` | Text read as HTML that may vanish or not render outside GitHub |
| `badges`, `static-badge` | More than 4 badges, and badges that are static images |
| `absolute-link` | Absolute link to the same repo (needs `repo` in facts) |
| `path` | Backticked repo paths that do not exist |
| `verify-tag` | Quick start has shell commands and no block anywhere is tagged `verify` |
| `lane-a` | The top block through Status is too long |

## What lint cannot do

- Tell whether a claim is true. `evidence` only proves the named file exists; read it.
- Spot two sentences that contradict each other. The persona test covers that.
- Judge voice. It catches known patterns only. The owner's own edits are the real calibration.

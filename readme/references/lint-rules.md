# Lint rules

`python scripts/readme/readme_lint.py [--strict] [--no-fs] [--summary]`

Errors fail the run. Warnings fail it with `--strict` (use `--strict` in CI). `--no-fs` skips file, link-target and command checks, so a README can be audited without its repo.

Silence a false positive on the same line or the line above:

```
<!-- readme-lint-ignore: rule-name -->
```

Give the reason in the commit message.

| Rule | Level | What it checks |
|---|---|---|
| `marker` | error | `<!-- readme-standard: 1.0 -->` present and equal to the facts `standard` |
| `h1` | error | One plain Markdown H1 containing the facts `name` |
| `heading` | error | Every H2 is in the spine |
| `heading-order` | error | H2s appear in spine order |
| `missing-section` | error | Sections the repo `type` requires exist |
| `heading-length` | warn | Headings of 4 words or fewer |
| `anchor-length` | warn | Anchors of 40 characters or fewer |
| `generated` | error | Generated blocks are balanced |
| `ledger`, `status-block` | error | Status holds the generated `status` and `ledger` blocks |
| `one-liner` | error | Facts `one_liner` appears verbatim under the H1 |
| `licence` | error | Licence section states the facts SPDX id |
| `em-dash` | error | No em dash, no spaced en dash |
| `emoji` | error | No emoji or pictograph |
| `banned-word` | error | Marketing wording (list in the script, `BANNED_ERROR`) |
| `weak-word` | warn | Vague wording (`BANNED_WARN`) |
| `opener` | error | "Whether you are", "Imagine", "Welcome to", "Let's" |
| `negative-parallelism` | warn | "not just", "X, not Y" used as a slogan |
| `staccato` | warn | Three or more very short sentences in a row |
| `rhetorical-question`, `exclamation` | warn | Questions and exclamation marks in prose |
| `absolute-claim` | warn | "always", "never", "zero", "100%" and similar with no evidence word (verified, tested, CI, checked, generated) on the line |
| `dot-chain` | warn | More than one line of `·` separated links, or `·` used as prose |
| `bold-lead-in` | warn | More than half the bullets in a section start with a bold label |
| `stale-date` | error | A past date on a line that reads as future (starts, will, due, launch) |
| `dated-fact` | warn | Any hardcoded date outside a generated block |
| `hardcoded-version` | warn | A full version number outside a generated block |
| `placeholder` | error | `{{...}}`, TODO, TBD, FIXME, `<!-- fill` left in |
| `secret` | error | Token and key patterns |
| `leak` | warn | Private IPs and internal-only wording |
| `personal-email` | warn | Personal mail domains (set `contact.allow_personal` to allow) |
| `voice` | error or warn | First person: error in `company`, warn outside What it is and Position in `studio` |
| `locale` | warn | Spelling of the other locale, and heading spelling |
| `render-safety` | warn | HTML outside `details`, `summary`, `picture`, `source`, `img`, `br`, `sub`, `sup`, `kbd` |
| `badges`, `static-badge` | warn | More than 4 badges, and badges that are static images |
| `length`, `lane-a` | warn or error | Total length and the top block through Status |
| `jargon` | warn | Technical terms in What it is, unless listed in `jargon_allow` |
| `anchor`, `dead-link` | error | Anchors resolve, relative links exist |
| `absolute-link` | warn | Absolute link to the same repo (set `repo` in facts) |
| `command` | error | `npm run X`, `npm test`, `pnpm X`, `yarn X`, `make X` in fences exist in the repo |
| `path` | warn | Backticked repo paths exist |

## What lint cannot do

- Detect a claim that is false but well formed, or two sentences that contradict each other. The verify step in `SKILL.md` and the persona test cover that.
- Judge voice. It catches known patterns only. The owner's edits in `voice-calibration.md` are the real calibration.

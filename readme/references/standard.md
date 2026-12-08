# README standard v1.0

## The idea

One README per repo is a router with layers. Each layer serves one kind of reader and stands on its own. Depth lives in fixed-name files under `docs/`. The README never grows into a pitch deck, a brand book or an ops manual.

## Layers and sections

Sections are H2 headings. Names are fixed. Order is fixed. A section that does not apply is omitted, never renamed.

| # | H2 heading | Layer | Reader | Required for |
|---|---|---|---|---|
| 1 | What it is | L1 Plain | Anyone, zero tech | all |
| 2 | Status | L1 Plain | Anyone | all; optional for `minimal` and `docs` |
| 3 | Position | L2 | Investors, marketing, partners | optional |
| 4 | Cost and impact | L3 | Operators | `infra` |
| 5 | Quick start | L3 Use | Consumers, integrators | most types |
| 6 | Usage | L3 Use | Developers | `library`, `cli`, `design-system`, `data-ml` |
| 7 | Configuration | L3 Use | Operators | `app`, `service`, `infra` |
| 8 | Compatibility | L3 Use | Integrators | `library` |
| 9 | Troubleshooting | L3 Use | Anyone stuck | optional |
| 10 | How it works | L4 | Engineers, architects | `service`, optional elsewhere |
| 11 | Repo map | L4 | Engineers, agents | `monorepo`, optional elsewhere |
| 12 | For agents | L5 | AI agents | when `AGENTS.md` exists (not `minimal`) |
| 13 | Develop | L6 | Contributors | optional |
| 14 | Docs | L6 | Anyone | `monorepo`, optional elsewhere |
| 15 | Citation | L6 | Researchers | `data-ml` with a `CITATION.cff` |
| 16 | Contributing and security | L6 | Contributors, reporters | facts `visibility: public` (not `minimal`) |
| 17 | Licence | L6 | Everyone | all |

Headings are 1 to 4 words. Anchors stay short and stable.

## Top block (L0)

In this order, directly under the H1:

1. The standard marker as the first line of the file: `<!-- readme-standard: 1.0 -->`.
2. `# Name` as plain Markdown. No HTML in the H1.
3. One plain sentence: the `one_liner` from the facts file, verbatim.
4. Optional tagline line (the product's own tagline, verbatim from facts).
5. Up to 4 badges, all live (CI status, release, licence from file). No static badges for claims.
6. A "Start here" line routing readers to their section.

## What it is (L1)

Three to five sentences. What it does, who it is for, why it exists. A reader with no technical background must follow it. No term that needs a definition. Studio profile may add up to three sentences on why it was built.

## Status (L1)

Two generated blocks:

- `status`: stage, one-line summary, last verified date.
- `ledger`: three columns, **Works today**, **Not yet**, **Will not do**. Every entry is a claim the repo can show.

This is the signature of the standard. Every README has it except `minimal` and, optionally, `docs`. Each `Works today` entry names its evidence (a test, a file) in the facts. Nothing about project state is written anywhere else in the README.

## Position (L2)

For investors, marketing and partners. A two-column table: Problem, Audience, Stage, Owner, Contact, with a link to `docs/OVERVIEW.md` for depth. Facts only. No traction, revenue, valuation or user counts in the README. No internal approval states.

## Quick start (L3)

- Prerequisites with versions.
- Copy-paste commands in a fence tagged `verify` (for example ```` ```bash verify ````). CI runs tagged blocks.
- The expected result in one sentence.

## For agents (L5)

Short. Points to `AGENTS.md` as the canonical source. Contains: the command table (install, build, test, lint, docs-sync check), the non-negotiables in one line each, and the rule "update this README when documented behaviour changes".

## Develop and release (L6)

Consumer content and maintainer content never mix. Secrets handling, signing keys and release operations link to `docs/RELEASING.md` or `SECURITY.md`. They are never inline.

## Generated blocks

```
<!-- generated:ledger start -->
...
<!-- generated:ledger end -->
```

Allowed names: `status`, `ledger`, `version` (may be inline). Written only by `readme_gen.py` from `docs/repo-facts.json` and the manifest. `status` and `ledger` sit inside Status. Lint skips date and version checks inside them. A marker written inside backticks or a code block is an example and is left alone.

## One fact, one place

A fact appears once. Version, dates, counts, stage and ledger entries are generated or linked. If a number cannot be generated or tested, it is removed or moved to a doc with a source.

## Size limits (defaults, set in facts)

- L0 plus L1 (through the end of Status): 60 non-blank lines.
- Whole README: warn above 400 lines, error above 700. Overflow moves to `docs/`.

## Spelling

One locale per repo, set in facts (`en-GB` default for this owner). Lint flags the other locale's spellings.

## Rendering

Plain Markdown. HTML limited to `details`, `summary`, `picture`, `source`, `img`, `br`, `sub`, `sup`, `kbd`. No centered blocks, no `div`, no inline styles. It must read correctly on GitHub, npm, PyPI, GitLab and an IDE preview.

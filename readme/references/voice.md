# Voice

Two profiles on one standard. The structure is identical. Only the register changes.

Both profiles were derived from the owner's description: an AI-native indie developer who builds passion projects and writes code for work. They are a starting point. Calibrate them with `voice-calibration.md` after the first three real READMEs.

## Rules for both profiles

1. **Plain declaratives.** Subject, verb, object. Specific nouns. Present tense.
2. **Instructions start with a verb.** "Run `npm ci`." Not "You will want to run".
3. **Numbers need a source.** Generated, tested, or linked. Otherwise delete the number.
4. **No em dashes.** Use a comma, colon, period or parentheses.
5. **No emojis. No exclamation marks.**
6. **No marketing adjectives.** The full list is in `lint-rules.md`. Examples: seamless, robust, powerful, cutting-edge, effortless, comprehensive, innovative.
7. **No negative parallelism** ("not X, but Y", "X, not Y") as a rhetorical device. Allowed only when it states a real technical contrast, with a lint ignore.
8. **No staccato runs.** Three or more short sentences in a row read as a slogan. Join them into one sentence with the real relationship between the parts.
9. **No rhetorical questions, no "Whether you are...", no "Let's", no "Welcome to".**
10. **Bold lead-ins only in reference tables.** Bullets are parallel items, not mini headings.
11. **Absolute claims need evidence on the same line.** "Zero runtime dependencies (checked in CI)" is allowed. "Nothing breaks" is not.
12. **Limits are written down.** The ledger's "Not yet" and "Will not do" columns are mandatory when they have entries.
13. **AI disclosure is plain.** If `ai_disclosure` is set in facts, state it once in `What it is` or `For agents`, as a fact. No apology, no boast.
14. **One fact, one place.**

## Studio profile (passion projects, personal and side-project orgs)

- First person singular is allowed in `What it is` and `Position` only. Everywhere else, the product is the subject.
- Builder's honesty: say what is built, what is mocked, what is next, and what is deliberately left out.
- One optional "why I built it" paragraph in `What it is`, three sentences at most.
- Short. Prefer fewer sections over thin sections.
- The product's own brand voice (for example a deadpan tone) stays in `marketing/` and `docs/BRAND.md`. The README states the tagline once, verbatim, and then describes the product plainly.

## Company profile (work, company orgs)

- No first person singular. The subject is the product or the company name.
- Formal and plain. Licence, trademark and contact lines are exact.
- Claims that read as marketing need a source in the same sentence or a link.
- Contacts are role-based addresses. No personal emails.
- No internal approval states, owner names, or review status in the README.

## Before and after

These are patterns, taken from the two READMEs the standard was built from.

| Before | After | Why |
|---|---|---|
| Claude writes. Code designs. Buffer publishes. A human vetoes. | Claude drafts each post, code renders the image, Buffer publishes it, and a person can veto any post before it goes out. | Staccato run becomes one sentence with the real relationships |
| A dossier, not a nightclub. | The interface looks like a case file: dark background, monospace type, stamps and redaction bars. | Slogan becomes a description |
| Every app updates without a release or any developer action. | Apps that use the hosted channel pick up a logo change without a release. Apps that use the npm package get it in the next minor release, which Renovate or Dependabot can open for you. | The first version contradicted the text after it |
| It costs ₹0 extra a month. | Runs on the GitHub Actions free tier. Budgets are in `docs/OPERATIONS.md`. | Number without a source becomes a link |
| One source, generated everywhere, updated everywhere. | The brand lives in one folder. A build step generates every platform package from it. | Anaphora becomes a fact |
| ... 14 controls joined by "·" in one sentence | A table with one control per row and what it does | Dense chains hide the content |
| Style with roles, not raw palette. | Use the semantic roles (`--hd-bg`, `--hd-fg`). They are the contrast-checked pairings. | Contrast becomes the reason |
| Starts Mon 30 Nov 2026 | Generated "last verified" date in the status block | Hardcoded dates go stale |

## Cadence check

Read the paragraph aloud. If it sounds like a slogan, a keynote or a launch post, rewrite it as a description of what the repo contains and does today.

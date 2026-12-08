# Persona test

The only direct test that one README serves everyone. A reader with no prior context gets the README and the top-level file tree, and nothing else. They answer the questions below. A wrong or missing answer fails the README.

## How to run

1. Use a fresh reader with no access to the repo's other files: a new agent session, a sub-agent if the user has asked for one, or a person who has not seen the project. Do not run it in the session that wrote the README.
2. Give it only `README.md` and the output of a top-level `ls`.
3. Ask the questions for each persona. Require a one-line answer and the section where it was found.
4. Score with the table. Any miss lists the section to fix.

If no fresh reader is available, simulate it: re-read only the README, answer from the text alone, and mark each answer `found` or `not found`. Say plainly that the test was simulated.

## Personas and questions

| Persona | Q1 | Q2 | Q3 |
|---|---|---|---|
| Consumer, no tech | What does this do, in one sentence? | Who is it for? | Can I use it today, and if not, what is missing? |
| Investor or partner | What problem does it address and for whom? | What stage is it at? | Who owns it, and how do I contact them? |
| Marketer | What is the one-line description and tagline to use? | What claims can I safely repeat? | Where are the brand and positioning docs? |
| Developer | How do I run it locally, and what do I need first? | How do I run the tests? | Where do I configure it? |
| Architect | What are the main components and how do they connect? | What are the key constraints or decisions? | Where is the security model described? |
| AI agent | What commands do I run to build, test and lint? | What must I never change without approval? | Which docs must I update when behaviour changes? |
| Maintainer | How do I release? | Where are secrets and keys handled? | How do I report a security issue? |

## Which personas apply

| Repo | Personas |
|---|---|
| `minimal` | Consumer, Developer |
| Any other type, always | Consumer, Developer |
| Has a `Position` section | add Investor or partner, Marketer |
| Has `How it works` | add Architect |
| Has `For agents` | add AI agent |
| Publishes releases or is public | add Maintainer |

Skip a single question when the thing it asks about does not exist (no releases, no brand docs, nothing to configure), and write `not applicable` with the reason.

## Pass rule

- Every applicable question answered correctly, with the right section named.
- No answer needed information that exists only outside the README and its links.
- Every command the reader would run appears in the README or in a linked doc.

## Record

Append the result to the commit message or PR description:

```
persona test: 6/6 personas pass (fresh reader)
```

or list each miss and the fix applied.

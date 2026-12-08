# Type modules

Set `type` in `docs/repo-facts.json`. The type decides which sections are required. Everything else in the spine stays optional and is included only when it applies.

Base requirement for every type: `What it is`, `Licence`. `Status` is required for all types except `minimal` and `docs`, where it is optional. Facts `visibility: public` adds `Contributing and security`, and an `AGENTS.md` file adds `For agents` (neither applies to `minimal`).

| Type | Also required | Content rules |
|---|---|---|
| `library` | Quick start, Usage, Compatibility | Install line that works today. Import examples that compile. Compatibility table: runtime and version ranges. Semver and support policy stated in Compatibility. |
| `app` | Quick start, Configuration | Local run with mock or sample data. Configuration is a table of every environment variable: name, purpose, required, default. One screenshot in `What it is` when the app has a UI. |
| `service` | Quick start, Configuration, How it works | API entry points listed or linked to a generated reference. Health check and port. Dependencies on other services. |
| `cli` | Quick start, Usage | Install, then the 3 most common commands with real output. Full reference links to `docs/` or generated help. Exit codes in Usage. |
| `infra` | Cost and impact, Quick start, Configuration | Cost and impact states what will be created or changed in the target account, what it costs to run, and how to remove it. Plan or dry-run command before apply. |
| `design-system` | Quick start, Usage | Outputs per platform in a table. Licence section separates code licence from brand-asset licence. Accessibility target stated and tied to a test. |
| `data-ml` | Quick start, Usage | Data or model source, licence of the data, size, and how it was produced. `Citation` section when a paper or `CITATION.cff` exists. Known limits and intended use in `What it is` or the ledger. |
| `template` | Quick start, Usage | What the template generates, which choices it makes for the user, how to rename and remove placeholder content. |
| `docs` | none beyond base | Docs repos: `Docs` section as the index. Build or preview command in `Quick start` when one exists. |
| `monorepo` | Repo map, Docs | The root README is a router. One row per package: path, one-line purpose, link to its own README. No per-package detail at the root. Each package README follows this standard with its own type. |
| `minimal` | Quick start or Usage | For scripts, gists and tiny utilities. Sections: What it is, Quick start (or Usage), Licence. Nothing else. |

## Choosing a type

1. Repo contains several deployable packages: `monorepo`.
2. Repo is mainly a published package others import: `library`.
3. Repo is a command others run: `cli`.
4. Repo is a running network service: `service`.
5. Repo is a user-facing application: `app`.
6. Repo provisions cloud resources: `infra`.
7. Repo is tokens, components or brand assets: `design-system`.
8. Repo is data, a model, a notebook set or research code: `data-ml`.
9. Repo is documentation or content only: `docs`.
10. Repo exists to be copied: `template`.
11. Repo is a single small script: `minimal`.

An agent skill or plugin takes `cli`: people invoke it and it ships commands.

A repo that fits two types takes the one its main reader needs first, and covers the second inside optional sections.

## Forks and vendored code

State the upstream in `What it is`, list what differs in the ledger, and keep the upstream licence in `Licence`.

## Private repos

Same standard. Write as if public. Skip `Position` unless the repo is meant for outside readers.

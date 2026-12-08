# Facts file: `docs/repo-facts.json`

The single source for what the README states about the project. `readme_gen.py` writes generated blocks from it. `readme_lint.py` validates it and checks the README against it.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `standard` | string | yes | Standard version, `"1.0"`. Must match the marker in the README. |
| `name` | string | yes | Product name. Must appear in the H1. |
| `one_liner` | string | yes | One plain sentence. Must appear verbatim under the H1. |
| `profile` | `"studio"` or `"company"` | yes | Voice profile. |
| `type` | string | yes | One of the types in `modules.md`. |
| `license.spdx` | string | yes | SPDX id, or `LicenseRef-Proprietary`. Checked against the Licence section and the LICENSE file. |
| `status.stage` | string | yes* | For example `pre-launch`, `alpha`, `beta`, `stable`, `maintenance`, `archived`. |
| `status.summary` | string | yes* | One sentence on the current state. |
| `status.verified_on` | `YYYY-MM-DD` | yes* | When the ledger was last checked against the repo. |
| `ledger.works` | list | yes* | Things that work today. Each entry: `{"text": "...", "evidence": "path"}`. A plain string is accepted and warned about. `evidence` may be a list. |
| `ledger.not_yet` | list of strings | yes* | Planned or blocked. Empty list allowed. |
| `ledger.wont` | list of strings | yes* | Deliberately out of scope. Empty list allowed. |
| `tagline` | string | no | The product's own tagline, verbatim. |
| `locale` | string | no | `en-GB` (default), `en-IN` or `en-US`. |
| `visibility` | `"public"` or `"private"` | no | `public` requires `Contributing and security`. |
| `repo` | string | no | `owner/name`. Used to flag absolute links to the same repo. |
| `version_source.file` | string | no | A `.json` or `.toml` manifest, or a `VERSION` file. Needed for a `version` block. |
| `version_source.key` | string | no | Key for JSON files, dots for nesting. Default `version`. |
| `contact.role_email` | string | no | Role-based address. |
| `contact.allow_personal` | boolean | no | `true` silences the personal-email warning. |
| `ai_disclosure` | string | no | One sentence on how AI agents are used. Stated verbatim in the README. |
| `jargon_allow` | list of strings | no | Technical words allowed in `What it is`. |
| `limits.lane_a` | number | no | Max non-blank lines through the end of Status. Default 60. |
| `limits.total_warn`, `limits.total_error` | number | no | Defaults 400 and 700. |
| `limits.verified_days` | number | no | Age at which `verified_on` is called stale. Default 120. |

\* Optional for the `minimal` and `docs` types.

## Updating

- Change the facts file first. Run `readme_gen.py`. Commit both.
- Bump `verified_on` only after re-checking every ledger entry against its evidence.

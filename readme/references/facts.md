# Facts file: `docs/repo-facts.json`

The single source for everything the README states about the project. `readme_gen.py` writes generated blocks from it. `readme_lint.py` checks the README against it.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `standard` | string | yes | Standard version, `"1.0"`. Must match the marker in the README. |
| `name` | string | yes | Product name. Must appear in the H1. |
| `one_liner` | string | yes | One plain sentence. Must appear verbatim under the H1. |
| `tagline` | string | no | The product's own tagline, verbatim. |
| `profile` | `"studio"` or `"company"` | yes | Voice profile. |
| `type` | string | yes | One of the types in `modules.md`. |
| `locale` | string | no | `en-GB` (default), `en-IN` or `en-US`. Spelling check. |
| `repo` | string | no | `owner/name`. Used to flag absolute links to the same repo. |
| `status.stage` | string | yes | For example `pre-launch`, `alpha`, `beta`, `stable`, `maintenance`, `archived`. |
| `status.summary` | string | yes | One sentence on the current state. |
| `status.verified_on` | `YYYY-MM-DD` | yes | When the owner or an agent last checked the ledger against the repo. |
| `ledger.works` | list of strings | yes | Things that work today and can be shown. |
| `ledger.not_yet` | list of strings | yes | Planned or blocked. Empty list allowed. |
| `ledger.wont` | list of strings | yes | Deliberately out of scope. Empty list allowed. |
| `version_source.file` | string | no | `package.json`, `pyproject.toml`, `Cargo.toml` or a `VERSION` file. |
| `version_source.key` | string | no | Key for JSON files. Default `version`. |
| `license.spdx` | string | yes | SPDX id, or `LicenseRef-Proprietary`. Must appear in the Licence section. |
| `contact.role_email` | string | no | Role-based address. |
| `contact.allow_personal` | boolean | no | Set `true` to silence the personal-email warning. |
| `ai_disclosure` | string | no | One sentence stating how AI agents are used to build the repo. |
| `jargon_allow` | list of strings | no | Technical words allowed in `What it is`. |
| `limits.lane_a` | number | no | Max non-blank lines through the end of Status. Default 60. |
| `limits.total_warn` / `limits.total_error` | number | no | Defaults 400 and 700. |

## Updating

- Change the facts file first. Run `python scripts/readme/readme_gen.py`. Commit both.
- `verified_on` is set by a human or by an agent that actually re-checked the ledger. Do not bump it to silence the date check.

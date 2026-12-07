<!-- readme-system:start v1.0 -->
## README rules

- `README.md` follows the readme standard v1.0. Use the `readme` skill if available. Otherwise use `scripts/readme/` and `docs/repo-facts.json`.
- Update `README.md` in the same change whenever commands, configuration, structure or status change.
- State only what the repo can prove. Every command, path, version and count is checked or generated. If unknown, omit it or ask.
- Edit generated blocks only with `python scripts/readme/readme_gen.py`.
- Do not edit `What it is`, the status ledger or `Position` without owner approval. Propose the change instead.
- No em dashes, emojis or marketing adjectives. Voice profile and locale are in `docs/repo-facts.json`.
- Before finishing: `python scripts/readme/readme_gen.py --check` and `python scripts/readme/readme_lint.py --strict` must pass.
<!-- readme-system:end -->

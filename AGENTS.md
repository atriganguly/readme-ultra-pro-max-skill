# Agent rules

- The scripts in `readme/scripts/` use the Python standard library only and run on Python 3.9 or newer.
- Add a test in `tests/test_scripts.py` for every behaviour change, and a row in `readme/references/lint-rules.md` for every new rule.
- Keep `readme/references/`, `readme/SKILL.md` and the scripts in agreement; a rule stated in one place must hold in the others.
- `README.md` follows its own standard. Change facts in `docs/repo-facts.json`, then run `python readme/scripts/readme_gen.py`.
- Ask the owner before changing `What it is` or the status ledger.
- Before finishing, run `python -m unittest discover -s tests`.

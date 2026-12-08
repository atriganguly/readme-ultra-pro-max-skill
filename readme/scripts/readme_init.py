#!/usr/bin/env python3
"""readme_init.py: set up the readme standard in a project without destroying anything.

Run from the skill folder:
  python <skill>/scripts/readme_init.py --root . --profile studio --type cli        (preview)
  python <skill>/scripts/readme_init.py --root . --profile studio --type cli --apply

Without --apply nothing is written; the planned changes and diffs are printed.
Existing files are never replaced, except:
  - the text between the readme-system markers in AGENTS.md
  - the copied scripts, and only with --upgrade
README.md itself is written only when the project has none.

Standard library only. Python 3.9+.
"""
import argparse
import difflib
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import readme_common as common  # noqa: E402

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = ("readme_common.py", "readme_lint.py", "readme_gen.py", "readme_verify.py")
BLOCK_RE = re.compile(r"<!--\s*readme-system:start[^>]*-->.*?<!--\s*readme-system:end\s*-->", re.S)


def asset(name):
    return common.read_text(os.path.join(SKILL, "assets", name))[0].replace("\r\n", "\n")


def facts_skeleton(profile, rtype, name):
    facts = {
        "standard": common.STANDARD,
        "name": name,
        "one_liner": "fill: one plain sentence",
        "profile": profile,
        "type": rtype,
        "locale": "en-GB",
        "license": {"spdx": "fill: SPDX id"},
    }
    if rtype not in common.NO_STATUS_TYPES:
        facts["status"] = {"stage": "fill: stage", "summary": "fill: one sentence", "verified_on": "fill: YYYY-MM-DD"}
        facts["ledger"] = {"works": [], "not_yet": [], "wont": []}
    return json.dumps(facts, indent=2) + "\n"


def with_block(text, block):
    """Insert or replace only the marked block; every other byte stays."""
    nl = common.newline_of(text)
    block = block.strip("\n").replace("\n", nl)
    found = BLOCK_RE.search(text)
    if found:
        return text[:found.start()] + block + text[found.end():]
    if not text:
        return block + nl
    gap = nl if text.endswith(nl) else nl + nl
    return text + gap + block + nl


def plan(root, profile, rtype, name, upgrade):
    """Return (writes, notes). writes: (relative path, old text or None, new text, bom)."""
    writes, notes = [], []

    def propose(rel, new, replace=False):
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            writes.append((rel, None, new, False))
            return
        old, bom = common.read_text(path)
        if old.replace("\r\n", "\n") == new.replace("\r\n", "\n"):
            return
        if replace:
            writes.append((rel, old, new.replace("\r\n", "\n").replace("\n", common.newline_of(old)), bom))
        else:
            notes.append("kept your %s (it differs from the standard one; compare by hand)" % rel)

    for script in SCRIPTS:
        source = common.read_text(os.path.join(SKILL, "scripts", script))[0].replace("\r\n", "\n")
        propose("scripts/readme/" + script, source, replace=upgrade)
    if not os.path.exists(os.path.join(root, "docs", "repo-facts.json")):
        propose("docs/repo-facts.json", facts_skeleton(profile, rtype, name))
    propose(".github/workflows/readme.yml", asset("readme-ci.yml"))
    if not os.path.exists(os.path.join(root, "README.md")):
        propose("README.md", asset("README.template.md"))
    else:
        notes.append("README.md exists and was not touched; use the migrate mode")

    # Minimal repos have no "For agents" section, so they get no AGENTS.md from us.
    agents_path = os.path.join(root, "AGENTS.md")
    if rtype != "minimal" or os.path.exists(agents_path):
        old, bom = common.read_text(agents_path) if os.path.exists(agents_path) else ("", False)
        new = with_block(old, asset("agents-block.md"))
        if new != old:
            writes.append(("AGENTS.md", old if os.path.exists(agents_path) else None, new, bom))
        claude_path = os.path.join(root, "CLAUDE.md")
        if os.path.exists(claude_path):
            old, bom = common.read_text(claude_path)
            if not re.search(r"(?m)^@(?:\./)?AGENTS\.md\s*$", old):
                nl = common.newline_of(old)
                gap = "" if not old else (nl if old.endswith(nl) else nl + nl)
                writes.append(("CLAUDE.md", old, old + gap + "@AGENTS.md" + nl, bom))
    return writes, notes


def main(argv=None):
    common.safe_output()
    ap = argparse.ArgumentParser(description="Set up the readme standard in a project.")
    ap.add_argument("--root", default=".")
    ap.add_argument("--profile", choices=common.PROFILES, required=True)
    ap.add_argument("--type", choices=sorted(common.REQUIRED), required=True, dest="rtype")
    ap.add_argument("--name", default=None, help="product name (default: folder name)")
    ap.add_argument("--apply", action="store_true", help="write the changes")
    ap.add_argument("--upgrade", action="store_true", help="also replace older copies of the scripts")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root)
    if not os.path.isdir(root):
        print("not a directory: %s" % root, file=sys.stderr)
        return 2
    writes, notes = plan(root, a.profile, a.rtype, a.name or os.path.basename(root), a.upgrade)
    for rel, old, new, bom in writes:
        print("%s %s" % ("create" if old is None else "change", rel))
        if old is not None and rel in ("AGENTS.md", "CLAUDE.md"):
            sys.stdout.writelines(difflib.unified_diff(
                old.replace("\r\n", "\n").splitlines(True), new.replace("\r\n", "\n").splitlines(True), rel, rel))
            print()
        if a.apply:
            path = os.path.join(root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            common.write_text(path, new, bom)
    for note in notes:
        print(note)
    if not writes:
        print("nothing to do")
    elif not a.apply:
        print("\npreview only; add --apply to write these %d files" % len(writes))
    return 0


if __name__ == "__main__":
    sys.exit(main())

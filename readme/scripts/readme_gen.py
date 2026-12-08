#!/usr/bin/env python3
"""readme_gen.py: fill generated blocks in README.md from docs/repo-facts.json.

Blocks (names are fixed):
  status   stage, summary, last verified date
  ledger   Works today / Not yet / Will not do table
  version  version string read from the manifest named in version_source

Usage:
  python scripts/readme/readme_gen.py [README.md] [--facts FILE] [--root DIR] [--all] [--check]

--check exits 1 if a block is missing or out of date (use in CI). Line endings and
everything outside the markers are left exactly as they are.
Standard library only. Python 3.9+.
"""
import argparse
import json
import os
import re
import sys
from itertools import zip_longest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import readme_common as common  # noqa: E402


class GenError(Exception):
    pass


def esc(cell):
    return " ".join(str(cell).split()).replace("|", "\\|")


def build_status(facts):
    s = facts.get("status") or {}
    missing = [k for k in ("stage", "summary", "verified_on") if not s.get(k)]
    if missing:
        raise GenError("facts status is missing: %s" % ", ".join(missing))
    summary = " ".join(str(s["summary"]).split())
    if summary[-1] not in ".!?":
        summary += "."
    return "**Stage:** %s. %s Last verified: %s." % (s["stage"], summary, s["verified_on"])


def build_ledger(facts):
    ledger = facts.get("ledger") or {}
    cols = [[text for text, _ in common.ledger_entries(ledger.get(k))] for k in ("works", "not_yet", "wont")]
    rows = ["| Works today | Not yet | Will not do |", "| --- | --- | --- |"]
    for row in zip_longest(*cols, fillvalue=""):
        rows.append("| %s | %s | %s |" % tuple(esc(c) for c in row))
    if len(rows) == 2:
        rows.append("|  |  |  |")
    return "\n".join(rows)


def toml_version(data):
    """Version from the package's own table, never from a dependency or tool table."""
    wanted = ("project", "tool.poetry", "package", "workspace.package")
    table, found = "", {}
    for line in data.splitlines():
        header = re.match(r"^\s*\[\[?\s*([^\]]+?)\s*\]\]?\s*(?:#.*)?$", line)
        if header:
            table = header.group(1)
            continue
        m = re.match(r"^\s*version\s*=\s*[\"']([^\"']+)[\"']", line)
        if m:
            found.setdefault(table, m.group(1))
    return next((found[t] for t in wanted if t in found), None)


def read_version(facts, root):
    source = facts.get("version_source")
    if not isinstance(source, dict) or not source.get("file"):
        raise GenError("README has a version block but facts have no version_source.file")
    path = os.path.join(root, source["file"])
    if not os.path.isfile(path):
        raise GenError("version file not found: %s" % source["file"])
    data = common.read_text(path)[0]
    value = None
    if path.endswith(".json"):
        try:
            value = json.loads(data)
        except ValueError as e:
            raise GenError("%s is not valid JSON: %s" % (source["file"], e))
        for part in source.get("key", "version").split("."):
            value = value.get(part) if isinstance(value, dict) else None
    elif path.endswith(".toml"):
        value = toml_version(data)
    elif os.path.basename(path).upper().startswith("VERSION"):
        value = data.strip().splitlines()[0].strip() if data.strip() else None
    if not value:
        raise GenError("no version found in %s" % source["file"])
    return str(value)


def generate(text, facts, root):
    """Return (new text, changed block names, block names present)."""
    doc = common.Document(text)
    nl = common.newline_of(text)
    spans, opened = [], None
    for name, kind, _, start, end in doc.markers:
        if kind == "start":
            if opened:
                raise GenError("generated block '%s' is never closed" % opened[0])
            opened = (name, end)
        else:
            if not opened or opened[0] != name:
                raise GenError("generated end '%s' without matching start" % name)
            spans.append((name, opened[1], start))
            opened = None
    if opened:
        raise GenError("generated block '%s' is never closed" % opened[0])

    changed, new_text = [], text
    for name, start, end in reversed(spans):
        body = text[start:end]
        if name == "status" and facts.get("status"):
            new = nl + build_status(facts) + nl
        elif name == "ledger" and facts.get("ledger") is not None:
            new = nl + build_ledger(facts).replace("\n", nl) + nl
        elif name == "version":
            value = read_version(facts, root)
            new = nl + value + nl if "\n" in body else value
        else:
            raise GenError("no facts for generated block '%s'" % name)
        if new != body:
            changed.append(name)
            new_text = new_text[:start] + new + new_text[end:]
    return new_text, changed, {s[0] for s in spans}


def run_one(readme, facts_path, root, check):
    facts = common.load_facts(facts_path)
    if facts is None:
        raise GenError("facts file not found: %s" % facts_path)
    text, bom = common.read_text(readme)
    new, changed, present = generate(text, facts, root)
    if facts.get("type") not in common.NO_STATUS_TYPES:
        missing = [b for b in ("status", "ledger") if facts.get(b) is not None and b not in present]
        if missing:
            print("%s: missing generated blocks: %s" % (readme, ", ".join(missing)))
            return 1
    names = ", ".join(sorted(set(changed)))
    if check:
        print("%s: %s" % (readme, "out of date: %s. Run readme_gen.py and commit." % names if changed else "generated blocks are current"))
        return 1 if changed else 0
    if changed:
        common.write_text(readme, new, bom)
    print("%s: %s" % (readme, "updated: " + names if changed else "no changes"))
    return 0


def main(argv=None):
    common.safe_output()
    ap = argparse.ArgumentParser(description="Fill the generated blocks of a README.")
    ap.add_argument("readme", nargs="?", default="README.md")
    ap.add_argument("--facts", default=None)
    ap.add_argument("--root", default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    if a.all:
        targets = [(p, os.path.dirname(p), None) for p in common.find_readmes(os.path.abspath(a.root or "."))]
    else:
        targets = [(a.readme, os.path.abspath(a.root or os.path.dirname(os.path.abspath(a.readme))), a.facts)]
    if not targets:
        print("no README found", file=sys.stderr)
        return 2
    code = 0
    for readme, root, facts in targets:
        try:
            if not os.path.isfile(readme):
                raise GenError("README not found: %s" % readme)
            code = max(code, run_one(readme, facts or os.path.join(root, "docs", "repo-facts.json"), root, a.check))
        except (GenError, common.FactsError, UnicodeDecodeError) as e:
            print("error: %s" % e, file=sys.stderr)
            code = 2
    return code


if __name__ == "__main__":
    sys.exit(main())

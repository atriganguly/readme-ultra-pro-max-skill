#!/usr/bin/env python3
"""readme_gen.py: fill generated blocks in README.md from docs/repo-facts.json.

Blocks (names are fixed):
  status   stage, summary, last verified date
  ledger   Works today / Not yet / Will not do table
  version  inline version string read from the manifest named in version_source

Usage:
  python scripts/readme/readme_gen.py [README.md] [--facts docs/repo-facts.json] [--check]

--check exits 1 if any block differs from what would be generated (use in CI).
Standard library only. Python 3.9+.
"""
import argparse
import json
import os
import re
import sys
from itertools import zip_longest


def esc(cell):
    return cell.replace("|", "\\|").replace("\n", " ").strip()


def build_status(facts):
    s = facts["status"]
    return "**Stage:** %s. %s Last verified: %s." % (s["stage"], s["summary"].rstrip(".") + ".", s["verified_on"])


def build_ledger(facts):
    lg = facts["ledger"]
    cols = [lg.get("works", []), lg.get("not_yet", []), lg.get("wont", [])]
    rows = ["| Works today | Not yet | Will not do |", "| --- | --- | --- |"]
    for a, b, c in zip_longest(*cols, fillvalue=""):
        rows.append("| %s | %s | %s |" % (esc(a), esc(b), esc(c)))
    if len(rows) == 2:
        rows.append("|  |  |  |")
    return "\n".join(rows)


def read_version(facts, root):
    vs = facts.get("version_source")
    if not vs:
        return None
    path = os.path.join(root, vs["file"])
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        data = f.read()
    if path.endswith(".json"):
        return str(json.loads(data).get(vs.get("key", "version"), "")) or None
    m = re.search(r"^\s*version\s*=\s*[\"']([^\"']+)[\"']", data, re.M)
    if m:
        return m.group(1)
    return data.strip().splitlines()[0] if os.path.basename(path).upper() == "VERSION" else None


BLOCK = re.compile(r"(<!--\s*generated:(?P<name>[\w-]+)\s+start\s*-->)(?P<body>.*?)(<!--\s*generated:(?P=name)\s+end\s*-->)", re.S)


def generate(text, facts, root):
    changed = []

    def repl(m):
        name, body = m.group("name"), m.group("body")
        inline = "\n" not in body and name == "version"
        if name == "status" and facts.get("status"):
            new = "\n" + build_status(facts) + "\n"
        elif name == "ledger" and facts.get("ledger") is not None:
            new = "\n" + build_ledger(facts) + "\n"
        elif name == "version":
            v = read_version(facts, root)
            new = v if v else body
        else:
            return m.group(0)
        if new != body:
            changed.append(name)
        return m.group(1) + new + m.group(4)

    return BLOCK.sub(repl, text), changed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("readme", nargs="?", default="README.md")
    ap.add_argument("--facts", default=None)
    ap.add_argument("--root", default=None)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root or os.path.dirname(os.path.abspath(a.readme)))
    facts_path = a.facts or os.path.join(root, "docs", "repo-facts.json")
    if not os.path.isfile(facts_path):
        print("facts file not found: %s" % facts_path, file=sys.stderr)
        return 2
    with open(facts_path, encoding="utf-8") as f:
        facts = json.load(f)
    with open(a.readme, encoding="utf-8") as f:
        text = f.read()
    new, changed = generate(text, facts, root)
    if a.check:
        if changed:
            print("generated blocks out of date: %s. Run readme_gen.py and commit." % ", ".join(sorted(set(changed))))
            return 1
        print("generated blocks are current")
        return 0
    if changed:
        with open(a.readme, "w", encoding="utf-8", newline="") as f:
            f.write(new)
        print("updated blocks: %s" % ", ".join(sorted(set(changed))))
    else:
        print("no changes")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""readme_verify.py: list or run the README code blocks you tagged `verify`.

Tag a block by adding the word to the fence info string:

    ```bash verify
    npm ci
    npm test
    ```

Without --run the script only lists the tagged blocks. With --run it executes each one
with `bash -eo pipefail` in --cwd (default: the README directory), with a timeout.
It never runs untagged blocks. Run it in CI or a clean checkout, not on a machine with
state you care about.

Standard library only. Python 3.9+.
"""
import argparse
import os
import re
import subprocess
import sys

FENCE = re.compile(r"^\s*(```+|~~~+)\s*(.*)$")


def extract(text):
    blocks, in_fence, info, buf, start, ch, ln = [], False, "", [], 0, "", 0
    for i, line in enumerate(text.split("\n"), 1):
        m = FENCE.match(line)
        if not in_fence and m:
            in_fence, info, buf, start = True, m.group(2).strip(), [], i
            ch, ln = m.group(1)[0], len(m.group(1))
        elif in_fence and m and m.group(1)[0] == ch and len(m.group(1)) >= ln and not m.group(2).strip():
            in_fence = False
            if "verify" in info.split():
                blocks.append((start, info, "\n".join(buf)))
        elif in_fence:
            buf.append(line)
    return blocks


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("readme", nargs="?", default="README.md")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--cwd", default=None)
    ap.add_argument("--timeout", type=int, default=300)
    a = ap.parse_args(argv)
    with open(a.readme, encoding="utf-8") as f:
        blocks = extract(f.read())
    cwd = a.cwd or os.path.dirname(os.path.abspath(a.readme))
    if not blocks:
        print("no blocks tagged `verify`")
        return 0
    failed = 0
    for start, info, code in blocks:
        label = "README line %d (%s)" % (start, info)
        if not a.run:
            print("would run: %s, %d command lines" % (label, len([c for c in code.splitlines() if c.strip() and not c.strip().startswith("#")])))
            continue
        print("running: %s" % label)
        try:
            r = subprocess.run(["bash", "-eo", "pipefail", "-c", code], cwd=cwd, timeout=a.timeout, capture_output=True, text=True)
        except subprocess.TimeoutExpired:
            print("FAIL (timeout): %s" % label)
            failed += 1
            continue
        if r.returncode != 0:
            print("FAIL (exit %d): %s\n%s" % (r.returncode, label, (r.stderr or r.stdout)[-1500:]))
            failed += 1
        else:
            print("PASS: %s" % label)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

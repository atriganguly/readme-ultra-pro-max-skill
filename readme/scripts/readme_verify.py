#!/usr/bin/env python3
"""readme_verify.py: list or run the README code blocks you tagged `verify`.

Tag a block by adding the word to the fence info string:

    ```bash verify
    npm ci
    npm test
    ```

Without --run the script only lists the tagged blocks. With --run it executes each one in
--cwd (default: the README directory) with a timeout: `bash`/`sh` blocks with
`bash -eo pipefail` (Git Bash on Windows), `powershell`/`pwsh` blocks with PowerShell.
It never runs untagged blocks. The commands come from the README, so read them first and
run in CI or a clean checkout.

Standard library only. Python 3.9+.
"""
import argparse
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import readme_common as common  # noqa: E402

POWERSHELL = {"powershell", "pwsh", "ps1"}
BASH = {"bash", "sh", "shell", "zsh"}


def extract(doc):
    """Return (line number, info, code) for each tagged block, indentation removed."""
    blocks, current = [], None
    for line in doc.lines:
        if not line.fence:
            continue
        if line.delimiter:
            if current is None:
                current = (line.n, line.info, [])
            else:
                if "verify" in current[1].split():
                    blocks.append((current[0], current[1], "\n".join(current[2])))
                current = None
        elif current is not None:
            lead = len(line.raw) - len(line.raw.lstrip(" "))
            current[2].append(line.raw[min(lead, line.indent):])
    return blocks


def find_bash():
    if os.name != "nt":
        return shutil.which("bash")
    # Windows: prefer Git Bash. System32\bash.exe is WSL and sees a different machine.
    git = shutil.which("git")
    candidates = []
    if git:
        base = os.path.dirname(os.path.dirname(git))
        for parent in (base, os.path.dirname(base)):
            candidates.append(os.path.join(parent, "bin", "bash.exe"))
    found = shutil.which("bash")
    if found and "system32" not in found.lower() and "windowsapps" not in found.lower():
        candidates.append(found)
    return next((c for c in candidates if os.path.isfile(c)), None)


def command_for(lang, code):
    if lang in POWERSHELL:
        shell = shutil.which("pwsh") or shutil.which("powershell")
        if not shell:
            return None
        script = "\n".join((
            "$ErrorActionPreference = 'Stop'",
            "$PSNativeCommandUseErrorActionPreference = $true",
            code,
            "if ($LASTEXITCODE) { exit $LASTEXITCODE }",
        ))
        return [shell, "-NoProfile", "-NonInteractive", "-Command", script]
    shell = find_bash()
    return [shell, "-eo", "pipefail", "-c", code] if shell else None


def main(argv=None):
    common.safe_output()
    ap = argparse.ArgumentParser(description="List or run README blocks tagged `verify`.")
    ap.add_argument("readme", nargs="?", default="README.md")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--cwd", default=None)
    ap.add_argument("--timeout", type=int, default=300)
    a = ap.parse_args(argv)
    try:
        doc = common.Document(common.read_text(a.readme)[0])
    except (OSError, UnicodeDecodeError) as e:
        print("cannot read %s: %s" % (a.readme, e), file=sys.stderr)
        return 2
    if doc.unclosed_fence:
        print("FAIL: code fence opened on line %d is never closed" % doc.unclosed_fence)
        return 1
    blocks = extract(doc)
    cwd = a.cwd or os.path.dirname(os.path.abspath(a.readme))
    if not blocks:
        print("no blocks tagged `verify`")
        return 0
    failed = 0
    for start, info, code in blocks:
        label = "README line %d (%s)" % (start, info)
        lang = info.split()[0].lower()
        if not a.run:
            count = len([c for c in code.splitlines() if c.strip() and not c.strip().startswith("#")])
            print("would run: %s, %d command lines" % (label, count))
            continue
        if lang not in BASH | POWERSHELL:
            print("FAIL (language '%s' cannot be run; use bash or powershell): %s" % (lang, label))
            failed += 1
            continue
        command = command_for(lang, code)
        if not command:
            print("FAIL (no %s found on this machine): %s" % ("PowerShell" if lang in POWERSHELL else "bash; install Git for Windows or", label))
            failed += 1
            continue
        print("running: %s" % label, flush=True)
        try:
            r = subprocess.run(command, cwd=cwd, timeout=a.timeout, capture_output=True,
                               encoding="utf-8", errors="replace")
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

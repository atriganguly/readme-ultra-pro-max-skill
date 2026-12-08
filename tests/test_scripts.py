"""Regression tests for the readme scripts. Run: python -m unittest discover -s tests"""
import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(REPO, "readme")
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import readme_common as common  # noqa: E402
import readme_gen  # noqa: E402
import readme_init  # noqa: E402
import readme_lint  # noqa: E402
import readme_verify  # noqa: E402

TODAY = datetime.date(2026, 12, 8)
ONE = "Tidy sorts files into dated folders."
MIT = "MIT License\n\nPermission is hereby granted, free of charge, to any person.\n"
FACTS = {
    "standard": "1.0", "name": "Tidy", "one_liner": ONE, "profile": "studio", "type": "cli",
    "license": {"spdx": "MIT"},
    "status": {"stage": "beta", "summary": "It runs.", "verified_on": "2026-12-01"},
    "ledger": {"works": [{"text": "Sorting", "evidence": "LICENSE"}], "not_yet": [], "wont": []},
}
BASE = """<!-- readme-standard: 1.0 -->
# Tidy

%s

## What it is

Tidy files your documents by the day you saved them.

## Status

<!-- generated:status start -->
**Stage:** beta. It runs. Last verified: 2026-12-01.
<!-- generated:status end -->

<!-- generated:ledger start -->
| Works today | Not yet | Will not do |
| --- | --- | --- |
| Sorting |  |  |
<!-- generated:ledger end -->

## Quick start

Run it.

## Usage

Sort a folder.

## Licence

MIT. See [LICENSE](LICENSE).
""" % ONE


def changed(**kw):
    facts = json.loads(json.dumps(FACTS))
    facts.update(kw)
    return facts


def usage(text):
    """BASE with extra content inside the Usage section."""
    return BASE.replace("Sort a folder.\n", "Sort a folder.\n\n" + text + "\n")


def quiet(fn, *args):
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(out):
        code = fn(*args)
    return code, out.getvalue()


class Case(unittest.TestCase):
    def project(self, readme=BASE, facts=FACTS, files=None):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        everything = {"README.md": readme, "LICENSE": MIT}
        if facts is not None:
            everything["docs/repo-facts.json"] = json.dumps(facts)
        everything.update(files or {})
        for name, text in everything.items():
            path = os.path.join(root, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(text if isinstance(text, bytes) else text.encode("utf-8"))
        return root

    def lint(self, readme=BASE, facts=FACTS, files=None, **kw):
        root = self.project(readme, facts, files)
        found, _ = readme_lint.lint(os.path.join(root, "README.md"), facts, root, False, TODAY, **kw)
        return found

    def rules(self, *args, **kw):
        return {(f.sev, f.rule) for f in self.lint(*args, **kw)}

    def assertClean(self, *args, **kw):
        self.assertEqual([], ["%s %s %s" % (f.sev, f.rule, f.msg) for f in self.lint(*args, **kw)])


class MustFail(Case):
    def test_baseline_is_clean(self):
        self.assertClean()

    def test_secrets_anywhere(self):
        # Built at run time so the repository holds no key-shaped text.
        keys = ["sk-" + "ant-api03-" + "A" * 24, "sk-" + "proj-" + "A" * 24, "github_" + "pat_" + "A" * 30,
                "sk_" + "live_" + "A" * 24, "AKIA" + "B" * 16]
        for key in keys:
            for wrapped in (key, "`%s`" % key, "<!--\n%s\n-->" % key, "```text\n%s\n```" % key):
                with self.subTest(key=key[:8], wrapped=wrapped[:4]):
                    self.assertIn(("error", "secret"), self.rules(usage(wrapped)))

    def test_missing_or_broken_facts(self):
        self.assertIn(("error", "facts"), self.rules(facts=None))
        self.assertNotIn(("error", "facts"), self.rules(facts=None, facts_required=False))
        self.assertIn(("error", "facts"), self.rules(facts={"type": "cli"}))
        self.assertIn(("error", "facts"), self.rules(facts=changed(profile="Company")))
        self.assertIn(("warn", "facts"), self.rules(facts=changed(profil="studio")))

    def test_old_verification_date_warns(self):
        status = {"stage": "beta", "summary": "It runs.", "verified_on": "2019-01-01"}
        self.assertIn(("warn", "stale-status"), self.rules(facts=changed(status=status)))

    def test_style_applies_to_headings(self):
        got = self.rules(usage("### Seamless \U0001F680 \u2014 setup"))
        for rule in ("emoji", "em-dash", "banned-word"):
            self.assertIn(("warn", rule), got)

    def test_licence_needs_the_whole_id(self):
        readme = BASE.replace("MIT. See", "There is no limit. See")
        self.assertIn(("error", "licence"), self.rules(readme))

    def test_licence_file_must_match(self):
        apache = {"LICENSE": "Apache License\nVersion 2.0, January 2004\n"}
        self.assertIn(("error", "licence-file"), self.rules(files=apache))

    def test_setext_heading_is_checked(self):
        self.assertIn(("error", "heading"), self.rules(usage("Pitch deck\n----------")))

    def test_reference_style_dead_link(self):
        self.assertIn(("error", "dead-link"), self.rules(usage("See [it][g].\n\n[g]: docs/NOPE.md")))

    def test_blocks_must_sit_in_status(self):
        start, end = BASE.index("<!-- generated:ledger"), BASE.index("## Quick start")
        moved = BASE[:start] + BASE[end:]
        moved = moved.replace("Sort a folder.\n", "Sort a folder.\n\n" + BASE[start:end])
        self.assertIn(("error", "ledger"), self.rules(moved))

    def test_evidence_must_exist(self):
        ledger = {"works": [{"text": "Sorting", "evidence": "tests/none.py"}], "not_yet": [], "wont": []}
        self.assertIn(("error", "evidence"), self.rules(facts=changed(ledger=ledger)))

    def test_unclosed_fence(self):
        self.assertIn(("error", "fence"), self.rules(BASE + "\n```bash verify\nfalse\n"))

    def test_missing_script(self):
        files = {"package.json": '{"scripts": {"test": "x"}}'}
        for command in ("npm run build", "pnpm --filter web build", "yarn deploy", "npm ci && npm run nope"):
            with self.subTest(command=command):
                self.assertIn(("error", "command"), self.rules(usage("```bash\n%s\n```" % command), files=files))

    def test_example_fixture_does_not_satisfy_commands(self):
        files = {"package.json": '{"scripts": {}}', "example/package.json": '{"scripts": {"build": "x"}}'}
        self.assertIn(("error", "command"), self.rules(usage("```bash\nnpm run build\n```"), files=files))

    def test_public_repo_needs_security_section(self):
        self.assertIn(("error", "missing-section"), self.rules(facts=changed(visibility="public")))


class MustPass(Case):
    def test_ordinary_writing(self):
        samples = [
            "It keeps a todo list.", "The sign-in uses a magic link.",
            "The archive is ready to copy after a clean checkout.", "Returns `Array<string>` values.",
            "See <https://example.com> for more.", "Write links as `[name](path/to/file.md)` in notes.",
            "Open a comment with `<!--` first.", "```html\n<p>{{ title }}</p>\n```",
            "```text\nmake sure the folder exists\n```",
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertClean(usage(sample), files={"Makefile": "x:\n\techo\n"})

    def test_io_is_not_first_person(self):
        self.assertNotIn(("warn", "voice"), self.rules(usage("Disk I/O is buffered."), facts=changed(profile="company")))

    def test_anchors_and_encoded_links(self):
        self.assertClean(usage("### The max_size option\n\nSee [it](#the-max_size-option) and [notes](docs/My%20Notes.md)."),
                         files={"docs/My Notes.md": "x"})
        self.assertClean(usage("### Again\n\nA.\n\n### Again\n\nGo [there](#again-1)."))

    def test_package_manager_builtins(self):
        files = {"package.json": '{"scripts": {"build": "x"}}'}
        self.assertClean(usage("```bash\npnpm --filter web build\npnpm install\nyarn add left-pad\n```"), files=files)

    def test_compatibility_may_name_versions(self):
        readme = BASE.replace("## Licence", "## Compatibility\n\n| Runtime | Range |\n| --- | --- |\n| Postgres | 15.4.0 |\n\n## Licence")
        self.assertClean(readme)

    def test_minimal_type(self):
        facts = {k: v for k, v in changed(type="minimal").items() if k not in ("status", "ledger")}
        readme = BASE[:BASE.index("## Status")] + BASE[BASE.index("## Quick start"):]
        self.assertClean(readme, facts=facts, files={"AGENTS.md": "x"})

    def test_ignore_comment(self):
        self.assertClean(usage("<!-- readme-lint-ignore: banned-word -->\nA robust joint."))


class Generator(Case):
    def run_gen(self, root, *args):
        return quiet(readme_gen.main, [os.path.join(root, "README.md")] + list(args))

    def read(self, root):
        with open(os.path.join(root, "README.md"), "rb") as f:
            return f.read()

    def test_keeps_crlf_and_bom(self):
        original = b"\xef\xbb\xbf" + BASE.replace("\n", "\r\n").encode()
        root = self.project(facts=changed(ledger={"works": ["New"], "not_yet": [], "wont": []}))
        with open(os.path.join(root, "README.md"), "wb") as f:
            f.write(original)
        self.assertEqual(0, self.run_gen(root)[0])
        self.assertEqual(original.replace(b"| Sorting |", b"| New |"), self.read(root))

    def test_leaves_fenced_and_inline_examples_alone(self):
        example = "```text\n<!-- generated:ledger start -->\nexample only\n<!-- generated:ledger end -->\n```\n\nUse `<!-- generated:status start -->`."
        root = self.project(usage(example))
        self.run_gen(root)
        self.assertIn(b"example only", self.read(root))
        self.assertEqual(0, self.run_gen(root, "--check")[0])

    def test_check_fails_without_blocks(self):
        root = self.project("# Tidy\n")
        self.assertEqual(1, self.run_gen(root, "--check")[0])

    def test_missing_version_source_fails(self):
        readme = usage("<!-- generated:version start -->9<!-- generated:version end -->")
        root = self.project(readme, changed(version_source={"file": "missing.toml"}))
        self.assertEqual(2, self.run_gen(root, "--check")[0])

    def test_version_comes_from_the_package_table(self):
        toml = '[tool.other]\nversion = "0.0.1"\n[project]\nversion = "2.0.0"\n'
        readme = usage("<!-- generated:version start -->0<!-- generated:version end -->")
        root = self.project(readme, changed(version_source={"file": "pyproject.toml"}), {"pyproject.toml": toml})
        self.run_gen(root)
        self.assertIn(b"start -->2.0.0<!--", self.read(root))

    def test_bad_input_gives_a_message_not_a_traceback(self):
        for facts in (b'{"type":"cli",}', json.dumps(changed(status={"stage": "beta"})).encode()):
            root = self.project(facts=None, files={"docs/repo-facts.json": facts})
            code, out = self.run_gen(root)
            self.assertEqual(2, code)
            self.assertIn("error:", out)

    def test_facts_with_bom(self):
        bom = b"\xef\xbb\xbf" + json.dumps(FACTS).encode()
        root = self.project(facts=None, files={"docs/repo-facts.json": bom})
        self.assertEqual(0, self.run_gen(root, "--check")[0])


class Verify(Case):
    def test_indented_block_is_dedented(self):
        doc = common.Document("- step\n\n  ```bash verify\n  cat <<EOF\n  hi\n  EOF\n  ```\n")
        self.assertEqual("cat <<EOF\nhi\nEOF", readme_verify.extract(doc)[0][2])

    def test_unclosed_fence_fails(self):
        root = self.project("```bash verify\nfalse\n")
        self.assertEqual(1, quiet(readme_verify.main, [os.path.join(root, "README.md"), "--run"])[0])

    @unittest.skipUnless(readme_verify.find_bash(), "no bash")
    def test_runs_bash_and_reports_failure(self):
        for code, expected in (("true", 0), ("false", 1)):
            root = self.project("```bash verify\n%s\n```\n" % code)
            self.assertEqual(expected, quiet(readme_verify.main, [os.path.join(root, "README.md"), "--run"])[0])

    @unittest.skipUnless(shutil.which("pwsh") or shutil.which("powershell"), "no PowerShell")
    def test_runs_powershell(self):
        for code, expected in (("Write-Output ok", 0), ("exit 3", 1)):
            root = self.project("```powershell verify\n%s\n```\n" % code)
            self.assertEqual(expected, quiet(readme_verify.main, [os.path.join(root, "README.md"), "--run"])[0])


class Init(Case):
    def run_init(self, root, *args):
        return quiet(readme_init.main, ["--root", root, "--profile", "studio", "--type", "cli"] + list(args))

    def snapshot(self, root):
        out = {}
        for dirpath, _, files in os.walk(root):
            for name in files:
                with open(os.path.join(dirpath, name), "rb") as f:
                    out[os.path.relpath(os.path.join(dirpath, name), root).replace(os.sep, "/")] = f.read()
        return out

    def test_preview_writes_nothing(self):
        root = self.project(facts=None)
        before = self.snapshot(root)
        self.assertEqual(0, self.run_init(root)[0])
        self.assertEqual(before, self.snapshot(root))

    def test_apply_keeps_existing_text_and_is_repeatable(self):
        files = {"AGENTS.md": b"# Mine\r\n\r\n- keep me\r\n", "CLAUDE.md": b"my rules\n",
                 ".github/workflows/readme.yml": b"mine\n"}
        root = self.project(facts=None, files=files)
        self.run_init(root, "--apply")
        first = self.snapshot(root)
        self.assertTrue(first["AGENTS.md"].startswith(files["AGENTS.md"]))
        self.assertNotIn(b"\n\n", first["AGENTS.md"].replace(b"\r\n", b""))
        self.assertEqual(b"my rules\n\n@AGENTS.md\n", first["CLAUDE.md"])
        self.assertEqual(b"mine\n", first[".github/workflows/readme.yml"])
        self.assertEqual(BASE.encode(), first["README.md"])
        self.run_init(root, "--apply")
        self.assertEqual(first, self.snapshot(root))
        self.assertEqual(1, first["AGENTS.md"].count(b"readme-system:start"))

    def test_copied_scripts_run_and_flag_the_blank_facts(self):
        root = self.project(facts=None, files={})
        os.remove(os.path.join(root, "README.md"))
        self.run_init(root, "--apply")
        r = subprocess.run([sys.executable, os.path.join(root, "scripts", "readme", "readme_lint.py")],
                           cwd=root, capture_output=True, encoding="utf-8", errors="replace")
        self.assertEqual(1, r.returncode, r.stderr)
        self.assertIn("placeholder", r.stdout)


class Shipped(Case):
    """The files in this repository must pass their own rules."""

    def check(self, folder):
        readme = os.path.join(folder, "README.md")
        # Judge the dates as of the day the ledger was verified, so this test cannot rot.
        day = common.load_facts(os.path.join(folder, "docs", "repo-facts.json"))["status"]["verified_on"]
        code, out = quiet(readme_lint.main, [readme, "--strict", "--today", day])
        self.assertEqual(0, code, out)
        code, out = quiet(readme_gen.main, [readme, "--check"])
        self.assertEqual(0, code, out)

    def test_repo_readme(self):
        self.check(REPO)

    def test_worked_example(self):
        self.check(os.path.join(SKILL, "assets", "example"))

    def test_example_facts_match(self):
        paths = ("repo-facts.example.json", "example/docs/repo-facts.json")
        a, b = (common.load_facts(os.path.join(SKILL, "assets", p)) for p in paths)
        self.assertEqual(a, b)

    def test_template_covers_the_spine_and_cannot_ship(self):
        text = common.read_text(os.path.join(SKILL, "assets", "README.template.md"))[0]
        titles = [t for level, t, _ in common.Document(text).headings if level == 2]
        self.assertEqual(readme_lint.SPINE, titles)
        self.assertIn(("error", "placeholder"), self.rules(text))

    def test_every_rule_is_documented(self):
        source = common.read_text(os.path.join(SKILL, "scripts", "readme_lint.py"))[0]
        docs = common.read_text(os.path.join(SKILL, "references", "lint-rules.md"))[0]
        rules = set(re.findall(r'add\((?:"error"|"warn"|sev), [^"\n]*?"([a-z0-9-]+)"', source))
        self.assertGreater(len(rules), 30)
        self.assertEqual([], sorted(r for r in rules if "`%s`" % r not in docs))


if __name__ == "__main__":
    unittest.main()

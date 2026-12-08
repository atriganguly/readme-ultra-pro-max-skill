#!/usr/bin/env python3
"""readme_lint.py: lint a README.md against the readme standard v1.0.

Standard library only. Python 3.9+.

Usage:
  python scripts/readme/readme_lint.py [README.md] [--facts FILE] [--root DIR] [--all]
         [--strict] [--no-fs] [--allow-no-facts] [--summary] [--json] [--today YYYY-MM-DD]

Errors (structure, facts, secrets, links, commands) fail the run. Warnings (wording and
style) are advice unless --strict is given.
Silence a false positive with:  <!-- readme-lint-ignore: rule-name -->
on the same line or the line above.
"""
import argparse
import datetime
import json
import os
import re
import sys
import unicodedata
from collections import Counter
from urllib.parse import unquote

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import readme_common as common  # noqa: E402
from readme_common import LIST_RE, STANDARD  # noqa: E402

# Order here is the required order.
SPINE = [
    "What it is", "Status", "Position", "Cost and impact", "Quick start", "Usage", "Configuration",
    "Compatibility", "Troubleshooting", "How it works", "Repo map", "For agents", "Develop", "Docs",
    "Citation", "Contributing and security", "Licence",
]
HEADING_INDEX = {name.lower(): (i, name) for i, name in enumerate(SPINE)}
HEADING_INDEX["license"] = HEADING_INDEX["licence"]
MINIMAL_SECTIONS = {"What it is", "Quick start", "Usage", "Licence"}

BANNED = [
    "seamless", "seamlessly", "robust", "powerful", "cutting-edge", "cutting edge",
    "state-of-the-art", "blazing", "blazing-fast", "blazingly", "effortless", "effortlessly",
    "leverage", "leverages", "leveraged", "leveraging", "empower", "empowers", "empowered",
    "empowering", "elevate", "elevates", "delve", "delves", "game-changing", "game changer",
    "revolutionary", "world-class", "best-in-class", "next-generation", "next-gen",
    "supercharge", "supercharged", "streamline", "streamlines", "streamlined", "holistic",
    "innovative", "sleek", "enterprise-grade", "meticulously", "lightning-fast",
    "magical", "bespoke", "synergy", "tapestry", "plethora", "myriad",
    "ever-evolving", "rapidly evolving", "testament to", "dive into", "deep dive",
    "in today's", "look no further", "unparalleled", "turnkey",
]
WEAK = [
    "comprehensive", "intuitive", "scalable", "production-ready", "battle-tested",
    "simply", "easy", "easily", "journey", "elegant", "beautiful", "unlock", "unlocks",
    "unlocked", "ecosystem", "landscape", "mission-critical", "reliable",
    "lightweight", "modern",
]
OPENERS = [
    r"\bwhether you(?:'re| are)\b", r"(?:^|[.!?]\s+)imagine\b", r"\bwelcome to\b", r"\blet's\b",
    r"\bin a world where\b", r"\bhave you ever\b", r"(?:^|[.!?]\s+)ready to\b",
]
NEG_PARALLEL = [
    r"\bnot (?:just|only|merely)\b",
    r"\bis(?:n't| not) (?:just|only|merely)\b",
    r"\bmore than just\b",
    r",\s+not (?:a|an|the|how|what|who|why|when)\b",
    r"\bit(?:'s| is) not [^.;]{1,60}, it(?:'s| is)\b",
]
ABSOLUTE = re.compile(
    r"\b(always|never|zero|without any|nothing (?:breaks|fails)|guarantee[sd]?|"
    r"every app|any developer action|no developer action|fully|completely|perfect(?:ly)?|"
    r"bulletproof|unbreakable|all platforms)\b|\b100%", re.I)
EVIDENCE = re.compile(r"\b(verified|tested|test|tests|CI|checked|asserted|measured|generated)\b", re.I)
JARGON = [
    "API", "SDK", "CLI", "CI", "CD", "CSP", "JWT", "OAuth", "JSON", "YAML", "TOML", "npm", "pnpm",
    "yarn", "pip", "Docker", "Kubernetes", "k8s", "TypeScript", "JavaScript", "React", "Next.js",
    "Postgres", "SQL", "REST", "GraphQL", "regex", "endpoint", "endpoints", "monorepo",
    "middleware", "webhook", "webhooks", "container", "containers", "repo", "commit", "monolith",
    "dependency", "dependencies", "runtime", "adapter", "adapters", "async", "schema", "mock",
    "mocks", "lint", "linter", "SRI", "TLS", "HTTP", "HTTPS", "DNS", "TCP", "CDN", "OAuth2",
    "OIDC", "SSO", "cron", "Redis", "ORM", "semver", "WCAG", "CSS", "HTML", "WebSocket",
    "pipeline", "tarball", "namespace", "binary", "binaries", "backend", "frontend", "stack",
]
PERSONAL_EMAIL = re.compile(r"[\w.+-]+@(?:gmail|yahoo|outlook|hotmail|proton|protonmail|icloud)\.[a-z.]+", re.I)
SECRETS = [re.compile(p) for p in (
    r"(?:AKIA|ASIA)[0-9A-Z]{16}",
    r"gh[pousr]_[A-Za-z0-9]{20,}",
    r"github_pat_[A-Za-z0-9_]{22,}",
    r"glpat-[A-Za-z0-9_\-]{20,}",
    r"(?<![\w-])sk-(?:ant-|proj-|svcacct-)[A-Za-z0-9_\-]{20,}",
    r"(?<![\w-])sk-[A-Za-z0-9]{20,}",
    r"(?<![\w-])[sr]k_live_[A-Za-z0-9]{16,}",
    r"xox[baprs]-[A-Za-z0-9-]{10,}",
    r"AIza[0-9A-Za-z_\-]{35}",
    r"npm_[A-Za-z0-9]{36}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
)]
INTERNAL = re.compile(r"\b(internal only|confidential|do not share|not for distribution|under NDA)\b", re.I)
PRIVATE_IP = re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")
PLACEHOLDER = re.compile(r"\{\{\s*fill:|\bTODO\b|\bTBD\b|\bFIXME\b|(?i:\blorem ipsum\b)")
SEMVER = re.compile(r"(?<![\d.])v?\d+\.\d+\.\d+(?!\.\d)(?:[-+][0-9A-Za-z.]+)?")
RUNTIME_VERSION = re.compile(r"(?:node|python|go|rust|ruby|php)\s*[>=<~^]*\s*v?\d+\.\d+\.\d+|\bor (?:newer|later)\b|[<>]=", re.I)
FUTURE_WORDS = re.compile(r"\b(starts?|begins?|will|upcoming|launch(?:es)?|first post|due|deadline|planned|expected|until)\b", re.I)
MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
MONTH_NUM = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
DATE_ISO = re.compile(r"\b(20\d{2})-(\d{2})-(\d{2})\b")
DATE_DMY = re.compile(r"\b(\d{1,2})\s+(%s)[a-z]*\.?,?\s+(20\d{2})\b" % MONTHS, re.I)
DATE_MDY = re.compile(r"\b(%s)[a-z]*\.?\s+(\d{1,2}),?\s+(20\d{2})\b" % MONTHS, re.I)
ALLOWED_HTML = {"details", "summary", "picture", "source", "img", "br", "sub", "sup", "kbd"}
SHELL_LANGS = {"", "bash", "sh", "shell", "console", "zsh", "powershell", "pwsh", "ps1", "cmd"}
US_UK = {
    "color": "colour", "colors": "colours", "colored": "coloured", "behavior": "behaviour",
    "behaviors": "behaviours", "center": "centre", "centers": "centres", "favorite": "favourite",
    "gray": "grey", "catalog": "catalogue", "neighbor": "neighbour", "defense": "defence",
}
UK_US = {v: k for k, v in US_UK.items()}
TARGET = r"<[^>]*>|(?:[^()\s]|\([^()\s]*\))+"
LINK_RE = re.compile(r"\]\(\s*(%s)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)" % TARGET)
REF_DEF_RE = re.compile(r"^ {0,3}\[[^\]^]+\]:\s+(<[^>]*>|\S+)")
HTML_REF_RE = re.compile(r"""\b(?:href|src|srcset)=["']([^"'\s]+)""", re.I)
HTML_ANCHOR_RE = re.compile(r"""<a\s[^>]*\b(?:id|name)=["']([^"']+)""", re.I)
AUTOLINK_RE = re.compile(r"<(?:[a-zA-Z][\w+.-]*:|[\w.+-]+@)[^<>\s]*>")
TAG_RE = re.compile(r"<\s*/?\s*([a-zA-Z][a-zA-Z0-9-]*)(?=[\s/>])[^<>]*>")
BADGE_RE = re.compile(r"!\[[^\]]*\]\(([^)]*(?:shields\.io|badge\.svg|badgen\.net)[^)]*)\)")

# Phrases that identify the text of a LICENSE file. First match wins.
LICENSE_TEXT = [
    ("AGPL-3.0", ["gnu affero general public license", "version 3"]),
    ("LGPL-3.0", ["gnu lesser general public license", "version 3"]),
    ("GPL-3.0", ["gnu general public license", "version 3"]),
    ("GPL-2.0", ["gnu general public license", "version 2"]),
    ("Apache-2.0", ["apache license", "version 2.0"]),
    ("MPL-2.0", ["mozilla public license", "2.0"]),
    ("Unlicense", ["free and unencumbered software released into the public domain"]),
    ("BSD-3-Clause", ["redistribution and use in source and binary forms", "endorse or promote"]),
    ("BSD-2-Clause", ["redistribution and use in source and binary forms"]),
    ("ISC", ["permission to use, copy, modify, and/or distribute this software"]),
    ("MIT", ["permission is hereby granted, free of charge"]),
]


def prose(s):
    """Reader-visible words only. Pass a Line.nocode value."""
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    s = re.sub(r"\[([^\]]*)\](?:\([^)]*(?:\([^)]*\))?[^)]*\)|\[[^\]]*\])", r"\1", s)
    s = AUTOLINK_RE.sub(" ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"https?://\S+", " ", s)


def word(w):
    return r"(?<![\w-])%s(?![\w-])" % re.escape(w)


class Finding:
    __slots__ = ("sev", "line", "rule", "msg")

    def __init__(self, sev, line, rule, msg):
        self.sev, self.line, self.rule, self.msg = sev, line, rule, msg


def collect_scripts(root):
    scripts, make_targets, found_pkg, found_make = set(), set(), False, False
    base = os.path.abspath(root)
    for dirpath, dirs, files in os.walk(base):
        depth = len(os.path.relpath(dirpath, base).split(os.sep))
        dirs[:] = [d for d in dirs if d not in common.SKIP_DIRS and depth < 4]
        if "package.json" in files:
            try:
                data = json.loads(common.read_text(os.path.join(dirpath, "package.json"))[0])
                found_pkg = True
                scripts.update((data.get("scripts") or {}).keys())
            except (ValueError, AttributeError):
                pass
        for name in ("Makefile", "makefile", "GNUmakefile"):
            if name in files:
                found_make = True
                with open(os.path.join(dirpath, name), encoding="utf-8", errors="ignore") as f:
                    for ln in f:
                        m = re.match(r"^([A-Za-z0-9_./\- ]+?)\s*:(?!=)", ln)
                        if m:
                            make_targets.update(m.group(1).split())
    return scripts, make_targets, found_pkg, found_make


PM_BUILTINS = {
    "install", "i", "add", "dlx", "exec", "ci", "init", "create", "remove", "rm", "up", "update",
    "upgrade", "link", "unlink", "pack", "publish", "audit", "set", "config", "workspaces", "global",
    "why", "list", "ls", "outdated", "store", "cache", "version", "info", "login", "logout", "x",
}
VALUE_FLAGS = {"--filter", "-F", "--dir", "-C", "--workspace", "--prefix", "--cwd"}


def missing_commands(line, info):
    """Yield (tool, script or target) named by a shell line."""
    if info == "console":
        if not re.match(r"^\s*[$>]\s", line):
            return
    line = re.sub(r"^\s*(?:PS [^>]*>|[$>])\s+", "", line)
    line = re.sub(r"(^|\s)#.*$", "", line)
    for part in re.split(r"&&|\|\||;|\|", line):
        tokens = part.split()
        while tokens and (re.match(r"^\w+=", tokens[0]) or tokens[0] in ("sudo", "time")):
            tokens.pop(0)
        if not tokens or tokens[0] not in ("npm", "pnpm", "yarn", "bun", "make"):
            continue
        tool, rest = tokens[0], tokens[1:]
        elsewhere = False
        while rest and (rest[0].startswith("-") or (tool == "make" and "=" in rest[0])):
            flag = rest.pop(0)
            if tool == "make" and flag in ("-C", "-f"):
                elsewhere = True
            if flag in VALUE_FLAGS or (tool == "make" and flag == "-f"):
                rest = rest[1:]
        if elsewhere or not rest:
            continue
        name = rest[0]
        if tool == "make":
            if re.fullmatch(r"[\w./-]+", name):
                yield "make", name
            continue
        if name in ("run", "run-script"):
            names = [t for t in rest[1:] if not t.startswith("-")]
            if names:
                yield "script", names[0]
        elif tool == "npm":
            if name in ("test", "start"):
                yield "script", name
        elif tool in ("pnpm", "yarn"):
            if name == "workspace":
                continue
            if name not in PM_BUILTINS and re.fullmatch(r"[\w:.-]+", name):
                yield "script", name


def check_licence_file(root, spdx, add, line):
    for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "LICENCE.md", "COPYING"):
        path = os.path.join(root, name)
        if os.path.isfile(path):
            with open(path, encoding="utf-8", errors="ignore") as f:
                body = " ".join(f.read().lower().split())
            for found, phrases in LICENSE_TEXT:
                if all(p in body for p in phrases):
                    parts = re.split(r"\s+(?:OR|AND)\s+|[()]", spdx)
                    if not any(re.sub(r"-(only|or-later)$", "", p) == found for p in parts):
                        add("error", line, "licence-file", "%s reads as %s but facts say %s" % (name, found, spdx))
                    return
            return
    if not spdx.startswith("LicenseRef"):
        add("warn", line, "licence-file", "facts say %s but there is no LICENSE file" % spdx)


def lint(readme_path, facts, root, no_fs, today, facts_required=True):
    text = common.read_text(readme_path)[0]
    doc = common.Document(text)
    lines = doc.lines
    findings = []

    def add(sev, line, rule, msg):
        if rule in doc.file_ignores or rule in doc.ignores.get(line, set()):
            return
        findings.append(Finding(sev, line, rule, msg))

    if facts is None:
        if facts_required:
            add("error", 1, "facts", "no facts file (docs/repo-facts.json); create it, or pass --allow-no-facts to audit")
    else:
        for sev, msg in common.validate_facts(facts, today):
            add(sev, 1, "facts", msg)
    facts = facts or {}

    def section(key):
        value = facts.get(key)
        return value if isinstance(value, dict) else {}

    profile = facts.get("profile")
    rtype = facts.get("type")
    locale = facts.get("locale", "en-GB")
    limits = section("limits")
    readme_dir = os.path.dirname(os.path.abspath(readme_path))

    # marker
    first = lines[0].raw.strip() if lines else ""
    marker = common.MARKER_RE.match(first)
    if not marker:
        add("error", 1, "marker", "the first line must be '<!-- readme-standard: %s -->'" % STANDARD)
    else:
        if marker.group(1) != STANDARD:
            add("warn", 1, "marker", "README is on standard %s, current is %s" % (marker.group(1), STANDARD))
        if facts.get("standard") and facts["standard"] != marker.group(1):
            add("error", 1, "marker", "facts standard %s does not match README marker %s" % (facts["standard"], marker.group(1)))

    if doc.unclosed_fence:
        add("error", doc.unclosed_fence, "fence", "code fence is never closed")
    if doc.unclosed_comment:
        add("error", doc.unclosed_comment, "comment", "HTML comment is never closed")

    # generated block balance
    open_gen = None
    seen_blocks = set()
    for name, kind, n, _, _ in doc.markers:
        if name not in common.GENERATED_BLOCKS:
            add("error", n, "generated", "unknown generated block '%s'" % name)
        if kind == "start":
            if open_gen:
                add("error", n, "generated", "nested or unclosed generated block '%s'" % open_gen[0])
            open_gen = (name, n)
        else:
            if not open_gen or open_gen[0] != name:
                add("error", n, "generated", "generated end '%s' without matching start" % name)
            else:
                seen_blocks.add((name, open_gen[1]))
            open_gen = None
    if open_gen:
        add("error", open_gen[1], "generated", "generated block '%s' is never closed" % open_gen[0])

    # headings
    headings = [(lv, common.plain_title(t), n) for lv, t, n in doc.headings]
    h1s = [h for h in headings if h[0] == 1]
    if not h1s:
        add("error", 1, "h1", "no plain Markdown H1 ('# Name') found")
    elif len(h1s) > 1:
        add("error", h1s[1][2], "h1", "more than one H1")
    elif isinstance(facts.get("name"), str) and facts["name"].lower() not in h1s[0][1].lower():
        add("error", h1s[0][2], "h1", "H1 does not contain facts name '%s'" % facts["name"])
    if h1s and "<" in lines[h1s[0][2] - 1].nocode:
        add("error", h1s[0][2], "h1", "no HTML in the H1")
    h2s = [h for h in headings if h[0] == 2]
    h2_line = {}
    last_idx = -1
    for _, title, n in h2s:
        key = title.lower().rstrip(":.")
        if key not in HEADING_INDEX:
            add("error", n, "heading", "H2 '%s' is not in the spine; use an allowed heading or an H3 inside one" % title)
            continue
        idx, canon = HEADING_INDEX[key]
        if canon in h2_line:
            add("error", n, "heading", "duplicate H2 '%s'" % canon)
        h2_line.setdefault(canon, n)
        if idx < last_idx:
            add("error", n, "heading-order", "H2 '%s' is out of spine order" % canon)
        last_idx = max(last_idx, idx)
        if canon == "Licence" and key != ("license" if locale == "en-US" else "licence"):
            add("warn", n, "locale", "heading spelling '%s' does not match locale %s" % (title, locale))
    for level, title, n in headings:
        if level > 1 and len(title.split()) > 4:
            add("warn", n, "heading-length", "heading '%s' is longer than 4 words" % title)
    anchors = common.slugs(doc.headings)
    for (_, _, n), anchor in zip(headings, anchors):
        if len(anchor) > 40:
            add("warn", n, "anchor-length", "anchor '#%s' is longer than 40 characters" % anchor)

    # required sections
    if rtype in common.REQUIRED:
        need = ["What it is"]
        if rtype not in common.NO_STATUS_TYPES:
            need.append("Status")
        need += common.REQUIRED[rtype] + ["Licence"]
        if rtype != "minimal":
            has_agents = not no_fs and os.path.isfile(os.path.join(root, "AGENTS.md"))
            if has_agents:
                need.append("For agents")
            if facts.get("visibility") == "public":
                need.append("Contributing and security")
        if rtype == "data-ml" and not no_fs and os.path.isfile(os.path.join(root, "CITATION.cff")):
            need.append("Citation")
        for name in need:
            if name not in h2_line:
                add("error", 1, "missing-section", "type '%s' requires section '%s'" % (rtype, name))
        if rtype == "minimal":
            if "Quick start" not in h2_line and "Usage" not in h2_line:
                add("error", 1, "missing-section", "type 'minimal' requires 'Quick start' or 'Usage'")
            for name, n in h2_line.items():
                if name not in MINIMAL_SECTIONS:
                    add("warn", n, "extra-section", "type 'minimal' does not use section '%s'" % name)

    # secrets: every line, wherever it sits
    for line in lines:
        if any(p.search(line.raw) for p in SECRETS):
            add("error", line.n, "secret", "possible secret; remove it and rotate the key")
        if PRIVATE_IP.search(line.raw):
            add("warn", line.n, "leak", "private IP address")

    # per-line rules
    seen_nav = 0
    section_bullets = {}
    loc_map = UK_US if locale == "en-US" else US_UK
    allow_personal = section("contact").get("allow_personal")
    current = None
    h2_at = {n: t for _, t, n in h2s}
    for line in lines:
        n = line.n
        current = h2_at.get(n, current)
        sec = HEADING_INDEX.get((current or "").lower(), (None, current))[1]
        in_gen = line.gen is not None
        if line.fence:
            if PLACEHOLDER.search(line.raw):
                add("error", n, "placeholder", "placeholder text left in code block")
            if not line.delimiter and sec != "Compatibility":
                m = SEMVER.search(line.raw)
                if m and not RUNTIME_VERSION.search(line.raw):
                    add("warn", n, "hardcoded-version", "hardcoded version '%s' in code block" % m.group(0))
            continue
        if line.hidden:
            continue
        shown, nocode = line.visible, line.nocode
        p = prose(nocode)
        low = p.lower()
        is_heading = shown.lstrip().startswith("#")
        is_table = shown.lstrip().startswith("|")
        if PLACEHOLDER.search(nocode):
            add("error", n, "placeholder", "placeholder or TODO text left in README")

        # wording, applied to headings too
        if "\u2014" in nocode or "\u2015" in nocode or re.search(r"\s\u2013\s", nocode):
            add("warn", n, "em-dash", "dash used as punctuation; use a comma, colon, period or parentheses")
        for ch in nocode:
            o = ord(ch)
            if ch in "\u00a9\u00ae\u2122\u00b0":
                continue
            if (0x1F000 <= o <= 0x1FAFF) or (0x2600 <= o <= 0x27BF) or o in (0x2B50, 0x2B06, 0x2B07) \
                    or (o >= 0x2190 and unicodedata.category(ch) == "So" and not (0x2500 <= o <= 0x259F)):
                add("warn", n, "emoji", "emoji or pictograph '%s'" % ch)
                break
        for w in BANNED:
            if re.search(word(w), low):
                add("warn", n, "banned-word", "marketing wording '%s'" % w)
        for w in WEAK:
            if re.search(word(w), low):
                add("warn", n, "weak-word", "vague wording '%s'" % w)
        stripped = LIST_RE.sub("", low).lstrip("#> ").strip()
        for pat in OPENERS:
            m = re.search(pat, stripped)
            if m:
                add("warn", n, "opener", "slogan-style phrasing '%s'" % m.group(0).strip(" .!?"))
        for w, good in loc_map.items():
            if re.search(word(w), low):
                add("warn", n, "locale", "spelling '%s' should be '%s' for locale %s" % (w, good, locale))
        if profile in common.PROFILES:
            fp = re.search(r"(?<![\w'/])(I|I'm|I've|I'll|I'd|[Mm]y|me)(?![\w'/])", p)
            if fp and (profile == "company" or sec not in ("What it is", "Position", None)):
                where = "in company profile" if profile == "company" else "outside What it is and Position"
                add("warn", n, "voice", "first person '%s' %s" % (fp.group(0), where))

        # HTML
        for tm in TAG_RE.finditer(AUTOLINK_RE.sub(" ", nocode)):
            tag = tm.group(1).lower()
            if tag not in ALLOWED_HTML and not (tag == "a" and HTML_ANCHOR_RE.search(nocode)):
                add("warn", n, "render-safety", "<%s> is read as HTML and may vanish; put it in backticks" % tm.group(1))
                break

        if PERSONAL_EMAIL.search(shown) and not allow_personal:
            add("warn", n, "personal-email", "personal email address; use a role-based address or set contact.allow_personal")
        m = INTERNAL.search(shown)
        if m:
            add("warn", n, "leak", "internal-only wording '%s'" % m.group(0))
        if is_heading:
            continue

        if not is_table:
            for pat in NEG_PARALLEL:
                m = re.search(pat, low)
                if m:
                    add("warn", n, "negative-parallelism", "'%s' reads as a slogan; state the contrast as a fact" % m.group(0).strip(" ,"))
                    break
            if p.rstrip().endswith("?") and not LIST_RE.match(shown):
                add("warn", n, "rhetorical-question", "question in prose")
            if "!" in p:
                add("warn", n, "exclamation", "exclamation mark")
        if not in_gen:
            m = ABSOLUTE.search(p)
            if m and not EVIDENCE.search(p):
                add("warn", n, "absolute-claim", "absolute claim '%s' with no evidence on the line" % m.group(0))
            dated = prose(nocode)  # a date in backticks is a path or an example
            for rx, order in ((DATE_ISO, "ymd"), (DATE_DMY, "dmy"), (DATE_MDY, "mdy")):
                for m in rx.finditer(dated):
                    parts = dict(zip(order, m.groups()))
                    month = parts["m"]
                    try:
                        day = datetime.date(int(parts["y"]), int(month) if month.isdigit() else MONTH_NUM[month.lower()[:3]], int(parts["d"]))
                    except (ValueError, KeyError):
                        continue
                    if "\u00a9" in shown or sec == "Licence":
                        continue
                    if day < today and FUTURE_WORDS.search(shown):
                        add("warn", n, "stale-date", "date %s is past but the line reads as future" % day.isoformat())
                    else:
                        add("warn", n, "dated-fact", "hardcoded date %s; move it into a generated block or a doc" % day.isoformat())
            m = SEMVER.search(prose(nocode))
            if m and sec != "Compatibility" and not RUNTIME_VERSION.search(shown):
                add("warn", n, "hardcoded-version", "hardcoded version '%s'; use a generated version block" % m.group(0))
        if not is_table and nocode.count(" \u00b7 ") >= 3:
            segments = [s.strip() for s in nocode.split(" \u00b7 ") if s.strip()]
            if all(re.fullmatch(r"\**\[[^\]]+\]\([^)]+\)\**", s) for s in segments):
                seen_nav += 1
                if seen_nav > 1:
                    add("warn", n, "dot-chain", "more than one line of '\u00b7' separated links")
            else:
                add("warn", n, "dot-chain", "'\u00b7' chain used as prose; use a list or a table")
        if LIST_RE.match(shown):
            bucket = section_bullets.setdefault(current or "", [0, 0, n])
            bucket[0] += 1
            if re.match(r"^\s*(?:[-*+]|\d+[.)])\s+\*\*[^*]+\*\*", shown):
                bucket[1] += 1
    for name, (total, bold, n) in section_bullets.items():
        if total >= 4 and bold / total > 0.5:
            add("warn", n, "bold-lead-in", "section '%s': %d of %d bullets start with a bold label" % (name, bold, total))

    # staccato runs
    blocks, cur, start = [], [], None

    def flush():
        if cur:
            blocks.append((start, " ".join(cur)))
            del cur[:]

    for line in lines:
        shown = line.nocode
        if line.fence or line.hidden or line.gen or not shown.strip() or shown.lstrip().startswith(("#", "|")):
            flush()
            continue
        if LIST_RE.match(shown):
            flush()
            blocks.append((line.n, LIST_RE.sub("", shown)))
            continue
        if not cur:
            start = line.n
        cur.append(shown.strip())
    flush()
    for n, block in blocks:
        run = 0
        for sentence in re.split(r"(?<=[.!?])\s+", prose(block).strip()):
            if sentence.endswith(".") and len(re.findall(r"[A-Za-z0-9'\u2019]+", sentence)) <= 4:
                run += 1
                if run == 3:
                    add("warn", n, "staccato", "three or more very short sentences in a row; join them")
            else:
                run = 0

    # links and anchors
    known_anchors = set(anchors)
    for line in lines:
        known_anchors.update(HTML_ANCHOR_RE.findall(line.nocode))
    repo = facts.get("repo")
    for line in lines:
        if line.fence or line.hidden:
            continue
        targets = LINK_RE.findall(line.nocode) + HTML_REF_RE.findall(line.nocode)
        ref = REF_DEF_RE.match(line.nocode)
        if ref:
            targets.append(ref.group(1))
        for t in targets:
            t = t.strip("<>")
            if re.match(r"^[a-zA-Z][\w+.-]+:|^//", t):
                if repo and re.match(r"^https://github\.com/%s/(blob|tree)/" % re.escape(repo), t):
                    add("warn", line.n, "absolute-link", "absolute link to this repo; use a relative link")
                continue
            if t.startswith("#"):
                if unquote(t[1:]) not in known_anchors:
                    add("error", line.n, "anchor", "anchor '%s' does not match any heading" % t)
                continue
            path = unquote(t.split("#")[0].split("?")[0])
            if no_fs or not path:
                continue
            base = root if path.startswith("/") else readme_dir
            if not os.path.exists(os.path.join(base, path.lstrip("/"))):
                add("error", line.n, "dead-link", "relative link target '%s' does not exist" % path)

    # badges
    badges = [(ln.n, url) for ln in lines if not ln.fence and not ln.hidden for url in BADGE_RE.findall(ln.nocode)]
    if len(badges) > 4:
        add("warn", badges[4][0], "badges", "%d badges; maximum is 4" % len(badges))
    for n, url in badges:
        if "img.shields.io/badge/" in url:
            add("warn", n, "static-badge", "static badge can go stale; use a live source")
    if sum(1 for ln in lines if "<picture" in ln.nocode and not ln.fence) > 1:
        add("warn", 1, "render-safety", "more than one <picture> block")

    # size
    total = len(lines)
    cap = limits.get("total_error", 700)
    if total > cap:
        add("error", 1, "length", "README is %d lines; limit %d. Move overflow to docs/" % (total, cap))
    elif total > limits.get("total_warn", 400):
        add("warn", 1, "length", "README is %d lines; move overflow to docs/" % total)
    status_line = h2_line.get("Status")
    if status_line:
        top = sum(1 for ln in lines if ln.raw.strip() and ln.n < doc.section_end(status_line))
        if top > limits.get("lane_a", 60):
            add("warn", status_line, "lane-a", "top block through Status is %d non-blank lines; cap is %d" % (top, limits.get("lane_a", 60)))

    def body_of(n, source="visible"):
        return " ".join(getattr(ln, source) for ln in lines[n:doc.section_end(n) - 1] if not ln.fence)

    # jargon in What it is
    allow = {str(j).lower() for j in facts.get("jargon_allow") or []}
    what = h2_line.get("What it is")
    if what:
        for line in lines[what:doc.section_end(what) - 1]:
            if line.fence or line.hidden:
                continue
            p = prose(line.nocode)
            for j in JARGON:
                if j.lower() not in allow and re.search(r"(?<![\w.-])%s(?![\w-])" % re.escape(j), p, re.I if j.islower() else 0):
                    add("warn", line.n, "jargon", "term '%s' in What it is; use plain words or add it to jargon_allow" % j)
                    break

    # facts consistency
    if facts:
        if h1s:
            first_h2 = h2s[0][2] if h2s else total + 1
            top = " ".join(ln.visible.strip() for ln in lines[h1s[0][2]:first_h2 - 1] if not ln.fence)
            for key, rule, sev in (("one_liner", "one-liner", "error"), ("tagline", "tagline", "warn")):
                if isinstance(facts.get(key), str) and facts[key] and facts[key] not in top:
                    add(sev, h1s[0][2], rule, "facts %s is not present verbatim under the H1" % key)
        disclosure = facts.get("ai_disclosure")
        if disclosure and rtype != "minimal":
            flat = prose(" ".join(ln.visible for ln in lines if not ln.fence))
            if " ".join(prose(disclosure).split()) not in " ".join(flat.split()):
                add("warn", what or 1, "ai-disclosure", "facts ai_disclosure is not stated verbatim")
        spdx = section("license").get("spdx")
        lic = h2_line.get("Licence")
        if isinstance(spdx, str) and spdx:
            if lic:
                body = body_of(lic)
                stated = re.search(r"(?<![\w.-])%s(?![\w-]|\.\w)" % re.escape(spdx), body, re.I)
                if not stated and not (spdx.startswith("LicenseRef") and "proprietary" in body.lower()):
                    add("error", lic, "licence", "Licence section does not state '%s'" % spdx)
            if not no_fs:
                check_licence_file(root, spdx, add, lic or 1)
        if rtype not in common.NO_STATUS_TYPES or status_line:
            for block, rule in (("status", "status-block"), ("ledger", "ledger")):
                if not isinstance(facts.get(block), dict):
                    continue
                places = [n for name, n in seen_blocks if name == block]
                if not places:
                    add("error", status_line or 1, rule, "missing generated block '%s' in Status" % block)
                elif status_line and not any(status_line < n < doc.section_end(status_line) for n in places):
                    add("error", places[0], rule, "generated block '%s' must sit inside Status" % block)
        day = common.parse_date(section("status").get("verified_on"))
        age = limits.get("verified_days", 120)
        if day and (today - day).days > age:
            add("warn", status_line or 1, "stale-status", "ledger last verified %d days ago; re-check it" % (today - day).days)
        if not no_fs:
            for text_, evidence in common.ledger_entries(section("ledger").get("works")):
                if not evidence:
                    add("warn", status_line or 1, "no-evidence", "'%s' has no evidence path in facts" % text_)
                for path in evidence:
                    if not os.path.exists(os.path.join(root, path)):
                        add("error", status_line or 1, "evidence", "evidence '%s' for '%s' does not exist" % (path, text_))

    # verify tags
    quick = h2_line.get("Quick start")
    if quick and not any(ln.fence and "verify" in ln.info.split() for ln in lines):
        for line in lines[quick:doc.section_end(quick) - 1]:
            if line.fence and line.delimiter and (line.info.split() or [""])[0].lower() in SHELL_LANGS - {""}:
                add("warn", line.n, "verify-tag", "no code block is tagged `verify`, so CI runs none of the commands")
                break

    # commands and paths
    if not no_fs:
        scripts, targets, found_pkg, found_make = collect_scripts(root)
        for line in lines:
            lang = (line.info.split() or [""])[0].lower()
            if not line.fence or line.delimiter or lang not in SHELL_LANGS:
                continue
            for tool, name in missing_commands(line.raw, lang):
                if tool == "make" and found_make and name not in targets:
                    add("error", line.n, "command", "make target '%s' not found" % name)
                elif tool == "script" and found_pkg and name not in scripts:
                    add("error", line.n, "command", "script '%s' not found in any package.json" % name)
        roots = {"docs", "scripts", "src", "web", "marketing", "platforms", "brand", ".github", "test", "tests", "packages", "apps"}
        for line in lines:
            if line.fence or line.hidden:
                continue
            for tok in re.findall(r"`([\w.\-]+(?:/[\w.\-]+)+/?)`", line.visible):
                first_part = tok.split("/")[0]
                if first_part in roots and os.path.isdir(os.path.join(root, first_part)) \
                        and not os.path.exists(os.path.join(root, tok.rstrip("/"))):
                    add("warn", line.n, "path", "path '%s' does not exist" % tok)

    findings.sort(key=lambda f: (f.line, f.rule))
    return findings, total


def main(argv=None):
    common.safe_output()
    ap = argparse.ArgumentParser(description="Lint a README against the readme standard.")
    ap.add_argument("readme", nargs="?", default="README.md")
    ap.add_argument("--facts", default=None, help="facts file (default: docs/repo-facts.json under --root)")
    ap.add_argument("--root", default=None, help="repo root (default: README directory)")
    ap.add_argument("--all", action="store_true", help="lint the root README and every nested README with the marker")
    ap.add_argument("--strict", action="store_true", help="warnings fail the run")
    ap.add_argument("--no-fs", action="store_true", help="skip file, link-target and command checks")
    ap.add_argument("--allow-no-facts", action="store_true", help="audit a repo that has no facts file yet")
    ap.add_argument("--summary", action="store_true", help="print counts per rule instead of every finding")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--today", default=None, help="YYYY-MM-DD, for testing")
    a = ap.parse_args(argv)
    today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
    if a.all:
        base = os.path.abspath(a.root or ".")
        targets = [(p, os.path.dirname(p), None) for p in common.find_readmes(base)]
    else:
        targets = [(a.readme, os.path.abspath(a.root or os.path.dirname(os.path.abspath(a.readme))), a.facts)]
    if not targets or not all(os.path.isfile(t[0]) for t in targets):
        print("README not found: %s" % (a.readme if not a.all else a.root or "."), file=sys.stderr)
        return 2
    failed, report = False, []
    for readme, root, facts_arg in targets:
        facts_path = facts_arg or os.path.join(root, "docs", "repo-facts.json")
        label = os.path.relpath(readme).replace(os.sep, "/") if a.all else os.path.basename(readme)
        try:
            facts = common.load_facts(facts_path)
            findings, count = lint(readme, facts, root, a.no_fs, today,
                                   facts_required=bool(facts_arg) or not (a.allow_no_facts or a.no_fs))
        except (common.FactsError, UnicodeDecodeError) as e:
            print(str(e), file=sys.stderr)
            return 2
        errors = sum(1 for f in findings if f.sev == "error")
        warns = len(findings) - errors
        failed = failed or bool(errors) or (a.strict and bool(warns))
        report += [{"file": label, "severity": f.sev, "line": f.line, "rule": f.rule, "message": f.msg} for f in findings]
        if a.json:
            continue
        if a.summary:
            counts = Counter((f.sev, f.rule) for f in findings)
            for (sev, rule), k in sorted(counts.items(), key=lambda x: (x[0][0], -x[1], x[0][1])):
                print("%-6s %-22s %d" % (sev, rule, k))
        else:
            for f in findings:
                print("%s:%d: %s [%s] %s" % (label, f.line, f.sev, f.rule, f.msg))
        print("%s: %d lines, %d errors, %d warnings%s" % (label, count, errors, warns, "" if facts is not None else " (no facts file)"))
    if a.json:
        print(json.dumps(report, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

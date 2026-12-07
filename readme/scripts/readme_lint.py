#!/usr/bin/env python3
"""readme_lint.py: lint a README.md against the readme standard v1.0.

Standard library only. Python 3.9+.

Usage:
  python scripts/readme/readme_lint.py [README.md] [--facts docs/repo-facts.json]
         [--root .] [--strict] [--no-fs] [--summary] [--json] [--today YYYY-MM-DD]

Exit code 1 when there are errors (or any finding with --strict).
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

STANDARD = "1.0"

# (canonical heading, accepted lowercase variants). Order here is the required order.
SPINE = [
    ("What it is", {"what it is"}),
    ("Status", {"status"}),
    ("Position", {"position"}),
    ("Cost and impact", {"cost and impact"}),
    ("Quick start", {"quick start"}),
    ("Usage", {"usage"}),
    ("Configuration", {"configuration"}),
    ("Compatibility", {"compatibility"}),
    ("Troubleshooting", {"troubleshooting"}),
    ("How it works", {"how it works"}),
    ("Repo map", {"repo map"}),
    ("For agents", {"for agents"}),
    ("Develop", {"develop"}),
    ("Docs", {"docs"}),
    ("Citation", {"citation"}),
    ("Contributing and security", {"contributing and security"}),
    ("Licence", {"licence", "license"}),
]
HEADING_INDEX = {}
for i, (canon, variants) in enumerate(SPINE):
    for v in variants:
        HEADING_INDEX[v] = (i, canon)

REQUIRED = {
    "base": ["What it is", "Status", "Licence"],
    "library": ["Quick start", "Usage", "Compatibility"],
    "app": ["Quick start", "Configuration"],
    "service": ["Quick start", "Configuration", "How it works"],
    "cli": ["Quick start", "Usage"],
    "infra": ["Cost and impact", "Quick start", "Configuration"],
    "design-system": ["Quick start", "Usage"],
    "data-ml": ["Quick start", "Usage"],
    "template": ["Quick start", "Usage"],
    "docs": [],
    "monorepo": ["Repo map", "Docs"],
    "minimal": [],
}

BANNED_ERROR = [
    "seamless", "seamlessly", "robust", "powerful", "cutting-edge", "cutting edge",
    "state-of-the-art", "blazing", "blazing-fast", "blazingly", "effortless", "effortlessly",
    "leverage", "leverages", "leveraged", "leveraging", "empower", "empowers", "empowered",
    "empowering", "elevate", "elevates", "delve", "delves", "game-changing", "game changer",
    "revolutionary", "world-class", "best-in-class", "next-generation", "next-gen",
    "supercharge", "supercharged", "streamline", "streamlines", "streamlined", "holistic",
    "innovative", "sleek", "enterprise-grade", "crafted", "meticulously", "lightning-fast",
    "magic", "magical", "bespoke", "synergy", "tapestry", "plethora", "myriad",
    "ever-evolving", "rapidly evolving", "testament to", "dive into", "deep dive",
    "in today's", "look no further", "unparalleled", "turnkey", "cutting edge",
]
BANNED_WARN = [
    "comprehensive", "intuitive", "scalable", "production-ready", "battle-tested",
    "simply", "easy", "easily", "journey", "elegant", "beautiful", "unlock", "unlocks",
    "unlocked", "ecosystem", "landscape", "seamless", "mission-critical", "reliable",
    "lightweight", "modern", "clean", "smart",
]
OPENERS = [
    r"\bwhether you(?:'re| are)\b", r"\bimagine\b", r"\bwelcome to\b", r"\blet's\b",
    r"\bin a world where\b", r"\bhave you ever\b", r"\bready to\b",
]
NEG_PARALLEL = [
    r"\bnot (?:just|only|merely)\b",
    r"\bis(?:n't| not) (?:just|only|merely)\b",
    r"\bmore than just\b",
    r",\s+not (?:a|an|the|how|what|who|why|when)\b",
    r"\bit(?:'s| is) not [^.;]{1,60}, it(?:'s| is)\b",
]
ABSOLUTE = re.compile(
    r"\b(always|never|zero|without any|nothing (?:breaks|fails)|100%|guarantee[sd]?|"
    r"every app|any developer action|no developer action|fully|completely|perfect(?:ly)?|"
    r"bulletproof|unbreakable|all platforms)\b", re.I)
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
SECRETS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"gho_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]
INTERNAL = re.compile(r"\b(internal only|confidential|do not share|not for distribution|under NDA)\b", re.I)
PRIVATE_IP = re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")
PLACEHOLDER = re.compile(r"\{\{|\bTODO\b|\bTBD\b|\bFIXME\b|\blorem ipsum\b|<!--\s*fill", re.I)
FENCE_PLACEHOLDER = re.compile(r"\{\{[\w ]+(?::[^}]*)?\}\}|\bTODO\b|\bTBD\b|\bFIXME\b")
SEMVER = re.compile(r"(?<![\d.])v?\d+\.\d+\.\d+(?!\.\d)(?:[-+][0-9A-Za-z.]+)?")
FUTURE_WORDS = re.compile(r"\b(starts?|begins?|will|upcoming|launch(?:es)?|first post|due|deadline|planned|expected|until)\b", re.I)
MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
MONTH_NUM = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
DATE_ISO = re.compile(r"\b(20\d{2})-(\d{2})-(\d{2})\b")
DATE_DMY = re.compile(r"\b(\d{1,2})\s+(%s)[a-z]*\.?,?\s+(20\d{2})\b" % MONTHS, re.I)
DATE_MDY = re.compile(r"\b(%s)[a-z]*\.?\s+(\d{1,2}),?\s+(20\d{2})\b" % MONTHS, re.I)
ALLOWED_HTML = {"details", "summary", "picture", "source", "img", "br", "sub", "sup", "kbd"}
SHELL_LANGS = {"", "bash", "sh", "shell", "console", "zsh", "powershell", "ps1", "cmd", "text"}
US_UK = {
    "color": "colour", "colors": "colours", "colored": "coloured", "behavior": "behaviour",
    "behaviors": "behaviours", "center": "centre", "centers": "centres", "favorite": "favourite",
    "gray": "grey", "catalog": "catalogue", "neighbor": "neighbour", "defense": "defence",
}
UK_US = {v: k for k, v in US_UK.items()}
FENCE_RE = re.compile(r"^\s*(```+|~~~+)\s*(.*)$")
GEN_START = re.compile(r"<!--\s*generated:([\w-]+)\s+start\s*-->")
GEN_END = re.compile(r"<!--\s*generated:([\w-]+)\s+end\s*-->")
IGNORE_RE = re.compile(r"<!--\s*readme-lint-ignore:\s*([\w\-, ]+?)\s*-->")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
LINK_RE = re.compile(r"\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
HTML_REF_RE = re.compile(r"""(?:href|src)=["']([^"']+)["']""", re.I)
TAG_RE = re.compile(r"<\s*/?\s*([a-zA-Z][a-zA-Z0-9]*)\b[^>]*>")
BADGE_RE = re.compile(r"!\[[^\]]*\]\(([^)]*(?:shields\.io|badge\.svg|badgen\.net)[^)]*)\)")


def slug(title):
    t = re.sub(r"<[^>]+>", "", title)
    t = re.sub(r"[`*_]", "", t)
    t = t.strip().lower()
    t = re.sub(r"[^\w\- ]", "", t, flags=re.UNICODE)
    return t.replace(" ", "-")


def prose(s):
    s = re.sub(r"<!--.*?-->", " ", s)
    s = re.sub(r"`[^`]*`", " ", s)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"https?://\S+", " ", s)
    return s


class Finding:
    __slots__ = ("sev", "line", "rule", "msg")

    def __init__(self, sev, line, rule, msg):
        self.sev, self.line, self.rule, self.msg = sev, line, rule, msg


def parse(text):
    """Return per-line records with fence, comment and generated-block state."""
    out = []
    in_fence, fence_char, fence_len, fence_info = False, "", 0, ""
    in_comment = False
    gen = None
    for i, raw in enumerate(text.split("\n"), 1):
        rec = {"n": i, "raw": raw, "fence": False, "info": "", "comment": False, "gen": None}
        m = FENCE_RE.match(raw)
        if in_fence:
            rec["fence"], rec["info"] = True, fence_info
            if m and m.group(1)[0] == fence_char and len(m.group(1)) >= fence_len and not m.group(2).strip():
                in_fence = False
        elif m:
            in_fence = True
            fence_char, fence_len, fence_info = m.group(1)[0], len(m.group(1)), m.group(2).strip()
            rec["fence"], rec["info"] = True, fence_info
        else:
            if in_comment:
                rec["comment"] = True
                if "-->" in raw:
                    in_comment = False
            else:
                stripped = re.sub(r"<!--.*?-->", "", raw)
                if "<!--" in stripped:
                    in_comment = True
                    rec["comment"] = True
        s, e = GEN_START.search(raw), GEN_END.search(raw)
        if not rec["fence"]:
            if s and not e:
                gen = s.group(1)
                rec["gen"] = gen
            elif e and not s:
                rec["gen"] = gen
                gen = None
            elif s and e:
                rec["gen"] = s.group(1)
            else:
                rec["gen"] = gen
        out.append(rec)
    return out


def load_facts(path):
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return None


def collect_scripts(root):
    scripts, make_targets, found_pkg = set(), set(), False
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in {"node_modules", ".git", ".venv", "dist", "build"}]
        depth = dirpath[len(root):].count(os.sep)
        if depth > 3:
            dirs[:] = []
            continue
        if "package.json" in files:
            try:
                with open(os.path.join(dirpath, "package.json"), encoding="utf-8") as f:
                    data = json.load(f)
                found_pkg = True
                scripts.update((data.get("scripts") or {}).keys())
            except Exception:
                pass
        if "Makefile" in files:
            with open(os.path.join(dirpath, "Makefile"), encoding="utf-8", errors="ignore") as f:
                for ln in f:
                    m = re.match(r"^([A-Za-z0-9_.\-]+)\s*:", ln)
                    if m:
                        make_targets.add(m.group(1))
    return scripts, make_targets, found_pkg


def lint(readme_path, facts, root, no_fs, today):
    with open(readme_path, encoding="utf-8") as f:
        text = f.read()
    recs = parse(text)
    findings = []
    ignores = {}
    for r in recs:
        m = IGNORE_RE.search(r["raw"])
        if m:
            rules = {x.strip() for x in m.group(1).split(",")}
            ignores.setdefault(r["n"], set()).update(rules)
            ignores.setdefault(r["n"] + 1, set()).update(rules)

    def add(sev, line, rule, msg):
        if rule in ignores.get(line, set()):
            return
        findings.append(Finding(sev, line, rule, msg))

    facts = facts or {}
    profile = facts.get("profile")
    rtype = facts.get("type")
    locale = facts.get("locale", "en-GB")
    limits = facts.get("limits", {})
    readme_dir = os.path.dirname(os.path.abspath(readme_path))

    # marker
    marker = re.search(r"<!--\s*readme-standard:\s*([\d.]+)\s*-->", text)
    if not marker:
        add("error", 1, "marker", "missing '<!-- readme-standard: %s -->' marker" % STANDARD)
    else:
        mline = text[:marker.start()].count("\n") + 1
        if marker.group(1) != STANDARD:
            add("warn", mline, "marker", "README is on standard %s, current is %s" % (marker.group(1), STANDARD))
        if facts.get("standard") and facts["standard"] != marker.group(1):
            add("error", mline, "marker", "facts standard %s does not match README marker %s" % (facts["standard"], marker.group(1)))

    # generated block balance
    open_gen = None
    for r in recs:
        if r["fence"]:
            continue
        s, e = GEN_START.search(r["raw"]), GEN_END.search(r["raw"])
        if s and not e:
            if open_gen:
                add("error", r["n"], "generated", "nested or unclosed generated block '%s'" % open_gen[0])
            open_gen = (s.group(1), r["n"])
        elif e and not s:
            if not open_gen or open_gen[0] != e.group(1):
                add("error", r["n"], "generated", "generated end '%s' without matching start" % e.group(1))
            open_gen = None
    if open_gen:
        add("error", open_gen[1], "generated", "generated block '%s' is never closed" % open_gen[0])

    # headings
    headings = []
    for r in recs:
        if r["fence"] or r["comment"]:
            continue
        m = HEADING_RE.match(r["raw"])
        if m:
            headings.append((len(m.group(1)), re.sub(r"[`*_]", "", m.group(2)).strip(), r["n"]))
    h1s = [h for h in headings if h[0] == 1]
    if not h1s:
        add("error", 1, "h1", "no plain Markdown H1 ('# Name') found")
    elif len(h1s) > 1:
        add("error", h1s[1][2], "h1", "more than one H1")
    elif facts.get("name") and facts["name"].lower() not in h1s[0][1].lower():
        add("error", h1s[0][2], "h1", "H1 does not contain facts name '%s'" % facts["name"])
    h2s = [h for h in headings if h[0] == 2]
    last_idx, seen = -1, set()
    present = set()
    for _, title, n in h2s:
        key = title.lower().rstrip(":.")
        if key not in HEADING_INDEX:
            add("error", n, "heading", "H2 '%s' is not in the spine; use an allowed heading or an H3 inside one" % title)
            continue
        idx, canon = HEADING_INDEX[key]
        present.add(canon)
        if canon in seen:
            add("error", n, "heading", "duplicate H2 '%s'" % canon)
        seen.add(canon)
        if idx < last_idx:
            add("error", n, "heading-order", "H2 '%s' is out of spine order" % canon)
        last_idx = max(last_idx, idx)
        loc_ok = {"Licence": {"en-GB": "licence", "en-IN": "licence", "en-US": "license"}}
        if canon == "Licence" and key != loc_ok["Licence"].get(locale, "licence"):
            add("warn", n, "locale", "heading spelling '%s' does not match locale %s" % (title, locale))
    for _, title, n in headings:
        if len(title.split()) > 4 and n != (h1s[0][2] if h1s else -1):
            add("warn", n, "heading-length", "heading '%s' is longer than 4 words" % title)
    if rtype:
        need = list(REQUIRED["base"])
        if rtype == "minimal":
            need = ["What it is", "Licence"]
        need += REQUIRED.get(rtype, [])
        if rtype == "docs":
            need = ["What it is", "Licence"]
        if facts.get("agents_md") or (not no_fs and os.path.isfile(os.path.join(root, "AGENTS.md"))):
            need.append("For agents")
        for n_ in need:
            if n_ not in present:
                add("error", 1, "missing-section", "type '%s' requires section '%s'" % (rtype, n_))
        if rtype == "minimal" and "Quick start" not in present and "Usage" not in present:
            add("error", 1, "missing-section", "type 'minimal' requires 'Quick start' or 'Usage'")
        if rtype not in REQUIRED:
            add("error", 1, "facts", "unknown type '%s'" % rtype)
    elif facts:
        add("error", 1, "facts", "facts file has no 'type'")

    # anchors
    slugs = {slug(t) for _, t, _ in headings}
    for _, title, n in headings:
        if len(slug(title)) > 40:
            add("warn", n, "anchor-length", "anchor '#%s' is longer than 40 characters" % slug(title))

    # per-line rules
    seen_nav = 0
    section_bullets = {}
    cur_section = None
    sec_range = {}
    for _, t, n in h2s:
        pass
    h2_lines = [(n, t) for _, t, n in h2s]
    def section_of(n):
        cur = None
        for ln, t in h2_lines:
            if ln <= n:
                cur = t
            else:
                break
        return cur

    for r in recs:
        n, raw = r["n"], r["raw"]
        in_gen = r["gen"] is not None
        if r["fence"]:
            for sp in SECRETS:
                if sp.search(raw):
                    add("error", n, "secret", "possible secret in code block")
            if PRIVATE_IP.search(raw):
                add("warn", n, "leak", "private IP address")
            if FENCE_PLACEHOLDER.search(raw):
                add("error", n, "placeholder", "placeholder text left in code block")
            if not in_gen and SEMVER.search(raw) and not re.search(r"(?:node|python|go|rust|ruby|php)\s*[>=<~^]*\s*v?\d+\.\d+\.\d+", raw, re.I):
                add("warn", n, "hardcoded-version", "hardcoded version '%s' in code block; use <version> or a generated value" % SEMVER.search(raw).group(0))
            continue
        if r["comment"]:
            continue
        for sp in SECRETS:
            if sp.search(raw):
                add("error", n, "secret", "possible secret")
        if PLACEHOLDER.search(re.sub(r"`[^`]*`", " ", raw)):
            add("error", n, "placeholder", "placeholder or TODO text left in README")
        if HEADING_RE.match(raw):
            continue
        if "—" in raw or "―" in raw or re.search(r"\s–\s", raw):
            add("error", n, "em-dash", "dash used as punctuation; use a comma, colon, period or parentheses")
        for ch in raw:
            o = ord(ch)
            if ch in "©®™°":
                continue
            cat = unicodedata.category(ch)
            if (0x1F000 <= o <= 0x1FAFF) or (0x2600 <= o <= 0x27BF) or (o >= 0x2190 and cat == "So" and not (0x2500 <= o <= 0x259F)) or o in (0x2B50, 0x2B06, 0x2B07):
                add("error", n, "emoji", "emoji or pictograph '%s'" % ch)
                break
        p = prose(raw)
        is_table = raw.lstrip().startswith("|")
        low = p.lower()
        for w in BANNED_ERROR:
            if re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(w), low):
                add("error", n, "banned-word", "marketing wording '%s'" % w)
        for w in BANNED_WARN:
            if re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(w), low) and w not in BANNED_ERROR:
                add("warn", n, "weak-word", "vague wording '%s'" % w)
        for pat in OPENERS:
            if re.search(pat, low):
                add("error", n, "opener", "slogan-style phrasing '%s'" % re.search(pat, low).group(0))
        if not is_table:
            for pat in NEG_PARALLEL:
                m = re.search(pat, low)
                if m:
                    add("warn", n, "negative-parallelism", "'%s' reads as a slogan; state the contrast as a fact or rewrite" % m.group(0).strip())
                    break
            if p.rstrip().endswith("?") and not LIST_RE.match(raw):
                add("warn", n, "rhetorical-question", "question in prose")
            if "!" in p:
                add("warn", n, "exclamation", "exclamation mark")
        if not in_gen and ABSOLUTE.search(p) and not EVIDENCE.search(p):
            add("warn", n, "absolute-claim", "absolute claim '%s' with no evidence on the line" % ABSOLUTE.search(p).group(0))
        # dates and versions outside generated blocks
        if not in_gen:
            for rx, kind in ((DATE_ISO, "iso"), (DATE_DMY, "dmy"), (DATE_MDY, "mdy")):
                for m in rx.finditer(raw):
                    try:
                        if kind == "iso":
                            d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                        elif kind == "dmy":
                            d = datetime.date(int(m.group(3)), MONTH_NUM[m.group(2).lower()[:3]], int(m.group(1)))
                        else:
                            d = datetime.date(int(m.group(3)), MONTH_NUM[m.group(1).lower()[:3]], int(m.group(2)))
                    except Exception:
                        continue
                    if "©" in raw or (section_of(n) or "").lower() in ("licence", "license"):
                        continue
                    if d < today and FUTURE_WORDS.search(raw):
                        add("error", n, "stale-date", "date %s is in the past but the line reads as future" % d.isoformat())
                    else:
                        add("warn", n, "dated-fact", "hardcoded date %s; move it into a generated block or a doc" % d.isoformat())
            if SEMVER.search(raw) and not re.search(r"(?:node|python|go|rust|ruby|php)\s*[>=<~^]*\s*v?\d+\.\d+\.\d+", raw, re.I):
                add("warn", n, "hardcoded-version", "hardcoded version '%s'; use <version> or a generated value" % SEMVER.search(raw).group(0))
        # leak
        if PERSONAL_EMAIL.search(raw) and not (facts.get("contact") or {}).get("allow_personal"):
            add("warn", n, "personal-email", "personal email address; use a role-based address or set contact.allow_personal")
        if INTERNAL.search(raw):
            add("warn", n, "leak", "internal-only wording '%s'" % INTERNAL.search(raw).group(0))
        if PRIVATE_IP.search(raw):
            add("warn", n, "leak", "private IP address")
        # dot chains
        if not is_table and raw.count(" · ") >= 3:
            segs = [s.strip() for s in raw.split(" · ")]
            all_links = all(re.fullmatch(r"\**\[[^\]]+\]\([^)]+\)\**", s) for s in segs if s)
            if all_links:
                seen_nav += 1
                if seen_nav > 1:
                    add("warn", n, "dot-chain", "more than one line of '·' separated links")
            else:
                add("warn", n, "dot-chain", "'·' chain used as prose; use a list or a table")
        # locale
        loc_map = US_UK if locale in ("en-GB", "en-IN") else UK_US
        for w, good in loc_map.items():
            if re.search(r"(?<![\w-])%s(?![\w-])" % w, low):
                add("warn", n, "locale", "spelling '%s' should be '%s' for locale %s" % (w, good, locale))
        # html
        for tm in TAG_RE.finditer(re.sub(r"<!--.*?-->", "", raw)):
            tag = tm.group(1).lower()
            if tag not in ALLOWED_HTML:
                add("warn", n, "render-safety", "HTML <%s> may not render outside GitHub" % tag)
                break
        # first person
        if profile:
            sec = section_of(n)
            fp = re.search(r"(?<![\w'])(I|I'm|I've|I'll|I'd|my|me)(?![\w'])", p)
            if fp:
                if profile == "company":
                    add("error", n, "voice", "first person '%s' not allowed in company profile" % fp.group(0))
                elif sec not in ("What it is", "Position", None):
                    add("warn", n, "voice", "first person '%s' outside What it is and Position (studio profile)" % fp.group(0))
        # bullets
        if LIST_RE.match(raw):
            sec = section_of(n) or ""
            b = section_bullets.setdefault(sec, [0, 0])
            b[0] += 1
            if re.match(r"^\s*(?:[-*+]|\d+[.)])\s+\*\*[^*]+\*\*", raw):
                b[1] += 1
    for sec, (total, bold) in section_bullets.items():
        if total >= 4 and bold / total > 0.5:
            add("warn", 1, "bold-lead-in", "section '%s': %d of %d bullets start with a bold label; use plain bullets" % (sec, bold, total))

    # staccato runs and paragraphs
    blocks, cur, start = [], [], None
    for r in recs:
        raw = r["raw"]
        skip = r["fence"] or r["comment"] or HEADING_RE.match(raw) or raw.lstrip().startswith("|") or r["gen"] is not None
        if skip or not raw.strip():
            if cur:
                blocks.append((start, " ".join(cur)))
                cur = []
            continue
        if LIST_RE.match(raw):
            if cur:
                blocks.append((start, " ".join(cur)))
                cur = []
            blocks.append((r["n"], LIST_RE.sub("", raw)))
            continue
        if not cur:
            start = r["n"]
        cur.append(raw.strip())
    if cur:
        blocks.append((start, " ".join(cur)))
    for n, b in blocks:
        sents = [s for s in re.split(r"(?<=[.!?])\s+", prose(b).strip()) if s]
        run = 0
        for s in sents:
            words = len(re.findall(r"[A-Za-z0-9'’]+", s))
            if words <= 4 and s.endswith("."):
                run += 1
                if run == 3:
                    add("warn", n, "staccato", "three or more very short sentences in a row; join them into one sentence")
            else:
                run = 0

    # links and anchors
    for r in recs:
        if r["fence"] or r["comment"]:
            continue
        n, raw = r["n"], r["raw"]
        targets = LINK_RE.findall(raw) + HTML_REF_RE.findall(raw)
        for t in targets:
            if re.match(r"^(https?:|mailto:|tel:|data:)", t):
                rep = facts.get("repo")
                if rep and re.match(r"^https://github\.com/%s/(blob|tree)/" % re.escape(rep), t):
                    add("warn", n, "absolute-link", "absolute link to this repo; use a relative link")
                continue
            if t.startswith("#"):
                if t[1:] not in slugs:
                    add("error", n, "anchor", "anchor '%s' does not match any heading" % t)
                continue
            if no_fs or t.startswith("/") or t.startswith("<"):
                continue
            path = t.split("#")[0].split("?")[0]
            if path and not os.path.exists(os.path.join(readme_dir, path)):
                add("error", n, "dead-link", "relative link target '%s' does not exist" % path)

    # badges
    badges = [(r["n"], m) for r in recs if not r["fence"] and not r["comment"] for m in BADGE_RE.findall(r["raw"])]
    if len(badges) > 4:
        add("warn", badges[4][0], "badges", "%d badges; maximum is 4" % len(badges))
    for n, url in badges:
        if "img.shields.io/badge/" in url:
            add("warn", n, "static-badge", "static badge can go stale; use a live source")
    pics = sum(1 for r in recs if not r["fence"] and not r["comment"] and "<picture" in r["raw"])
    if pics > 1:
        add("warn", 1, "render-safety", "more than one <picture> block")

    # size and lanes
    nonblank = [r for r in recs if r["raw"].strip()]
    total = len(recs)
    if total > limits.get("total_error", 700):
        add("error", 1, "length", "README is %d lines; limit %d. Move overflow to docs/" % (total, limits.get("total_error", 700)))
    elif total > limits.get("total_warn", 400):
        add("warn", 1, "length", "README is %d lines; move overflow to docs/" % total)
    status_line = next((n for _, t, n in h2s if t.lower() == "status"), None)
    if status_line:
        after = [n for n, _ in h2_lines if n > status_line]
        end = after[0] if after else total + 1
        lane = sum(1 for r in recs if r["raw"].strip() and r["n"] < end)
        cap = limits.get("lane_a", 60)
        if lane > cap:
            add("warn", status_line, "lane-a", "top block through Status is %d non-blank lines; cap is %d" % (lane, cap))

    # jargon in What it is
    allow = {j.lower() for j in facts.get("jargon_allow", [])}
    wi = next((n for _, t, n in h2s if t.lower() == "what it is"), None)
    if wi:
        after = [n for n, _ in h2_lines if n > wi]
        end = after[0] if after else total + 1
        for r in recs:
            if wi < r["n"] < end and not r["fence"] and not r["comment"]:
                p = prose(r["raw"])
                for j in JARGON:
                    if j.lower() in allow:
                        continue
                    if re.search(r"(?<![\w.-])%s(?![\w-])" % re.escape(j), p, re.I if j.islower() else 0):
                        add("warn", r["n"], "jargon", "term '%s' in What it is; explain it in plain words or add it to jargon_allow" % j)
                        break

    # facts consistency
    if facts:
        if h1s and facts.get("one_liner"):
            start = h1s[0][2]
            first_h2 = next((n for _, _, n in h2s), total + 1)
            top = " ".join(r["raw"] for r in recs if start < r["n"] < first_h2 and not r["fence"])
            if facts["one_liner"] not in top:
                add("error", start, "one-liner", "facts one_liner is not present verbatim under the H1")
        spdx = (facts.get("license") or {}).get("spdx")
        lic = next((n for _, t, n in h2s if t.lower() in ("licence", "license")), None)
        if spdx and lic:
            after = [n for n, _ in h2_lines if n > lic]
            end = after[0] if after else total + 1
            body = " ".join(r["raw"] for r in recs if lic < r["n"] < end)
            if spdx.lower() not in body.lower() and not (spdx.startswith("LicenseRef") and "proprietary" in body.lower()):
                add("error", lic, "licence", "Licence section does not state '%s'" % spdx)
        gens = {r["gen"] for r in recs if r["gen"]}
        if facts.get("ledger") is not None and "ledger" not in gens:
            add("error", status_line or 1, "ledger", "missing generated block 'ledger' in Status")
        if facts.get("status") and "status" not in gens:
            add("error", status_line or 1, "status-block", "missing generated block 'status' in Status")
        ver = facts.get("version_source")
        if ver and "version" in " ".join(x["raw"] for x in recs) and False:
            pass

    # commands
    if not no_fs:
        scripts, targets, found_pkg = collect_scripts(root)
        for r in recs:
            if r["fence"] and (r["info"].split(" ")[0].lower() in SHELL_LANGS):
                line = re.sub(r"^\s*[$>]\s*", "", r["raw"])
                if line.lstrip().startswith(("```", "~~~")):
                    continue
                if found_pkg:
                    for m in re.finditer(r"\bnpm run(?:-script)? ([\w:.\-]+)", line):
                        if m.group(1) not in scripts:
                            add("error", r["n"], "command", "npm script '%s' not found in any package.json" % m.group(1))
                    for m in re.finditer(r"\bnpm (test|start)\b", line):
                        if m.group(1) not in scripts:
                            add("error", r["n"], "command", "npm script '%s' not found in any package.json" % m.group(1))
                    for m in re.finditer(r"\b(?:pnpm|yarn)(?: run)? ([\w:.\-]+)", line):
                        name = m.group(1)
                        if name in {"install", "i", "add", "dlx", "exec", "ci", "init", "create", "remove", "up", "link", "pack", "publish", "audit", "set", "config", "-v", "--version", "workspace", "workspaces", "global", "install --frozen-lockfile"}:
                            continue
                        if name not in scripts:
                            add("error", r["n"], "command", "script '%s' not found in any package.json" % name)
                for m in re.finditer(r"\bmake ([\w\-]+)", line):
                    if targets and m.group(1) not in targets:
                        add("error", r["n"], "command", "make target '%s' not found" % m.group(1))
        for r in recs:
            if r["fence"] or r["comment"]:
                continue
            for m in re.finditer(r"`([\w.\-]+(?:/[\w.\-]+)+/?)`", r["raw"]):
                tok = m.group(1)
                first = tok.split("/")[0]
                if first in {"docs", "scripts", "src", "web", "marketing", "platforms", "brand", ".github", "test", "tests", "packages", "apps"} and os.path.isdir(os.path.join(root, first)):
                    if not os.path.exists(os.path.join(root, tok.rstrip("/"))):
                        add("warn", r["n"], "path", "path '%s' does not exist" % tok)
    return findings, len(recs)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lint a README against the readme standard.")
    ap.add_argument("readme", nargs="?", default="README.md")
    ap.add_argument("--facts", default=None, help="facts file (default: docs/repo-facts.json next to --root)")
    ap.add_argument("--root", default=None, help="repo root (default: README directory)")
    ap.add_argument("--strict", action="store_true", help="warnings fail the run")
    ap.add_argument("--no-fs", action="store_true", help="skip file, link-target and command checks (README-only audit)")
    ap.add_argument("--summary", action="store_true", help="print counts per rule instead of every finding")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--today", default=None, help="YYYY-MM-DD, for testing")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root or os.path.dirname(os.path.abspath(a.readme)))
    facts_path = a.facts or os.path.join(root, "docs", "repo-facts.json")
    facts = load_facts(facts_path)
    today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
    findings, nlines = lint(a.readme, facts, root, a.no_fs, today)
    findings.sort(key=lambda f: (f.line, f.rule))
    errors = sum(1 for f in findings if f.sev == "error")
    warns = sum(1 for f in findings if f.sev == "warn")
    if a.json:
        print(json.dumps([{"severity": f.sev, "line": f.line, "rule": f.rule, "message": f.msg} for f in findings], indent=2))
    elif a.summary:
        c = Counter((f.sev, f.rule) for f in findings)
        for (sev, rule), k in sorted(c.items(), key=lambda x: (x[0][0], -x[1], x[0][1])):
            print("%-6s %-22s %d" % (sev, rule, k))
    else:
        for f in findings:
            print("%s:%d: %s [%s] %s" % (os.path.basename(a.readme), f.line, f.sev, f.rule, f.msg))
    if not a.json:
        print("\n%s: %d lines, %d errors, %d warnings%s" % (os.path.basename(a.readme), nlines, errors, warns, "" if facts else " (no facts file: facts checks skipped)"))
    return 1 if errors or (a.strict and warns) else 0


if __name__ == "__main__":
    sys.exit(main())

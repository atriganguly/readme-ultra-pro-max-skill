#!/usr/bin/env python3
"""readme_common.py: the one Markdown scanner and facts loader every script shares.

Standard library only. Python 3.9+.
"""
import datetime
import json
import os
import re
import sys

STANDARD = "1.0"
PROFILES = ("studio", "company")
LOCALES = ("en-GB", "en-IN", "en-US")

# type -> sections required on top of "What it is" and "Licence" (and "Status", see below)
REQUIRED = {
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
NO_STATUS_TYPES = ("minimal", "docs")
GENERATED_BLOCKS = ("status", "ledger", "version")
KNOWN_KEYS = {
    "standard", "name", "one_liner", "tagline", "profile", "type", "locale", "repo", "visibility",
    "status", "ledger", "version_source", "license", "contact", "ai_disclosure", "jargon_allow",
    "limits",
}
SKIP_DIRS = {
    "node_modules", ".git", ".venv", "venv", "dist", "build", "vendor", "target", "fixtures",
    "testdata", "example", "examples", "__pycache__",
}

MARKER_RE = re.compile(r"^<!--\s*readme-standard:\s*([\d.]+)\s*-->$")
GEN_RE = re.compile(r"^<!--\s*generated:([\w-]+)\s+(start|end)\s*-->$")
IGNORE_RE = re.compile(r"^<!--\s*readme-lint-ignore(-file)?:\s*([\w\-, ]+?)\s*-->$")
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
ATX_RE = re.compile(r"^ {0,3}(#{1,6})(?:\s+(.*?))??(?:\s+#+)?\s*$")
SETEXT_RE = re.compile(r"^ {0,3}(=+|-+)\s*$")
LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")


def safe_output():
    """Never crash while printing a character the console cannot show."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError):
            pass


def read_text(path):
    """Return (text, had_bom) with line endings left exactly as they are on disk."""
    with open(path, "rb") as f:
        data = f.read()
    bom = data.startswith(b"\xef\xbb\xbf")
    return data.decode("utf-8-sig"), bom


def write_text(path, text, bom=False):
    with open(path, "wb") as f:
        f.write((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))


def newline_of(text):
    return "\r\n" if "\r\n" in text else "\n"


class Line:
    def __init__(self, n, raw, offset):
        self.n = n
        self.raw = raw            # without the line ending
        self.offset = offset      # position of the line start in the full text
        self.fence = False        # part of a fenced code block, delimiters included
        self.delimiter = False
        self.info = ""            # fence info string
        self.indent = 0           # indentation of the opening fence
        self.visible = raw        # comments removed, inline code kept
        self.nocode = raw         # comments and inline code removed
        self.comments = []        # (text, start offset, end offset) for comments closed here
        self.gen = None           # name of the generated block this line belongs to
        self.hidden = False       # the whole line is inside or only a comment


class Document:
    def __init__(self, text):
        self.text = text
        self.lines = []
        self.markers = []         # (name, "start"|"end", line number, start offset, end offset)
        self.ignores = {}         # line number -> set of rules
        self.file_ignores = set()
        self.unclosed_fence = None
        self.unclosed_comment = None
        self._scan()
        self._mark_generated()
        self.headings = self._headings()   # (level, title, line number)

    def _scan(self):
        offset = 0
        fence = None              # (char, length, info, indent, line number)
        comment = None            # (parts, start offset, line number)
        for n, chunk in enumerate(self.text.split("\n"), 1):
            raw = chunk[:-1] if chunk.endswith("\r") else chunk
            line = Line(n, raw, offset)
            m = FENCE_RE.match(raw)
            if fence:
                line.fence, line.info, line.indent = True, fence[2], fence[3]
                if m and m.group(2)[0] == fence[0] and len(m.group(2)) >= fence[1] and not m.group(3).strip():
                    line.delimiter = True
                    fence = None
            elif comment is None and m and not (m.group(2)[0] == "`" and "`" in m.group(3)):
                info, indent = m.group(3).strip(), len(m.group(1))
                fence = (m.group(2)[0], len(m.group(2)), info, indent, n)
                line.fence = line.delimiter = True
                line.info, line.indent = info, indent
            else:
                comment = self._inline(line, comment)
            if line.fence:
                line.visible = line.nocode = ""
            self.lines.append(line)
            offset += len(chunk) + 1
        if fence:
            self.unclosed_fence = fence[4]
        if comment:
            self.unclosed_comment = comment[2]

    def _inline(self, line, comment):
        """Split a line into visible text and comments; inline code wins over '<!--'."""
        raw, i = line.raw, 0
        visible, nocode = [], []
        started_hidden = comment is not None
        while i < len(raw):
            if comment is not None:
                end = raw.find("-->", i)
                if end < 0:
                    comment[0].append(raw[i:])
                    break
                comment[0].append(raw[i:end + 3])
                body = "\n".join(comment[0])
                self._comment(line, body, comment[1], line.offset + end + 3, comment[2])
                comment, i = None, end + 3
                continue
            if raw.startswith("<!--", i):
                comment = ([], line.offset + i, line.n)
                continue
            if raw[i] == "`":
                run = len(raw) - i - len(raw[i:].lstrip("`"))
                close = re.compile(r"(?<!`)`{%d}(?!`)" % run).search(raw, i + run)
                if close:
                    visible.append(raw[i:close.end()])
                    nocode.append(" ")
                    i = close.end()
                else:
                    visible.append(raw[i:i + run])
                    nocode.append(raw[i:i + run])
                    i += run
                continue
            visible.append(raw[i])
            nocode.append(raw[i])
            i += 1
        line.visible, line.nocode = "".join(visible), "".join(nocode)
        line.hidden = not line.visible.strip() and (started_hidden or comment is not None or "<!--" in raw)
        return comment

    def _comment(self, line, body, start, end, start_line):
        line.comments.append((body, start, end))
        m = GEN_RE.match(body)
        if m:
            self.markers.append((m.group(1), m.group(2), line.n, start, end))
        m = IGNORE_RE.match(body)
        if m:
            rules = {x.strip() for x in m.group(2).split(",")}
            if m.group(1):
                self.file_ignores |= rules
            else:
                for n in (start_line, line.n, line.n + 1):
                    self.ignores.setdefault(n, set()).update(rules)

    def _mark_generated(self):
        opened = {}
        for name, kind, n, _, _ in self.markers:
            if kind == "start":
                opened[name] = n
            elif name in opened:
                for line in self.lines[opened.pop(name) - 1:n]:
                    line.gen = name

    def _headings(self):
        out = []
        previous = None           # candidate paragraph line for a setext heading
        for line in self.lines:
            if line.fence or line.hidden:
                previous = None
                continue
            text = line.visible
            m = ATX_RE.match(text)
            if m:
                out.append((len(m.group(1)), (m.group(2) or "").strip(), line.n))
                previous = None
                continue
            s = SETEXT_RE.match(text)
            if s and previous:
                out.append((1 if s.group(1)[0] == "=" else 2, previous.visible.strip(), previous.n))
                previous = None
                continue
            stripped = text.strip()
            plain = stripped and not s and not LIST_RE.match(text) and not stripped.startswith(("|", ">", "<")) \
                and not text.startswith("    ")
            previous = line if plain else None
        return out

    def section_end(self, heading_line):
        for level, _, n in self.headings:
            if level <= 2 and n > heading_line:
                return n
        return len(self.lines) + 1

    def section_of(self, n):
        current = None
        for level, title, ln in self.headings:
            if level == 2 and ln <= n:
                current = title
        return current


def plain_title(title):
    t = re.sub(r"!?\[([^\]]*)\](?:\([^)]*\)|\[[^\]]*\])", r"\1", title)
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"(?<!\w)_+(.+?)_+(?!\w)", r"\1", t)
    return re.sub(r"[`*]", "", t).strip()


def slugs(headings):
    """GitHub-style anchors, including the -1, -2 suffix for repeats."""
    seen, out = {}, []
    for _, title, _ in headings:
        base = re.sub(r"[^\w\- ]", "", plain_title(title).lower()).replace(" ", "-")
        count = seen.get(base, 0)
        seen[base] = count + 1
        out.append(base if not count else "%s-%d" % (base, count))
    return out


class FactsError(Exception):
    pass


def load_facts(path):
    """Return the facts dict, None when the file is absent, or raise FactsError."""
    if not os.path.isfile(path):
        return None
    try:
        data = json.loads(read_text(path)[0])
    except (ValueError, UnicodeDecodeError) as e:
        raise FactsError("%s is not valid JSON: %s" % (path, e))
    if not isinstance(data, dict):
        raise FactsError("%s must hold a JSON object" % path)
    return data


def ledger_entries(items):
    """Normalise ledger entries to (text, [evidence paths])."""
    out = []
    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict):
            ev = item.get("evidence") or []
            out.append((str(item.get("text", "")), [ev] if isinstance(ev, str) else [str(x) for x in ev]))
        else:
            out.append((str(item), []))
    return out


def parse_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return None
    try:
        return datetime.date(*map(int, value.split("-")))
    except ValueError:
        return None


def validate_facts(facts, today):
    """Return a list of (severity, message)."""
    out = []

    def err(msg):
        out.append(("error", msg))

    def text(obj, key, label):
        value = obj.get(key)
        if not isinstance(value, str) or not value.strip():
            err("'%s' is required and must be a non-empty string" % label)
        elif "fill:" in value:
            err("'%s' still holds a placeholder" % label)

    for key in sorted(set(facts) - KNOWN_KEYS):
        out.append(("warn", "unknown key '%s' (typo?)" % key))
    for key in ("standard", "name", "one_liner", "profile", "type"):
        text(facts, key, key)
    if facts.get("profile") and facts["profile"] not in PROFILES:
        err("profile '%s' must be one of: %s" % (facts["profile"], ", ".join(PROFILES)))
    if facts.get("type") and facts["type"] not in REQUIRED:
        err("type '%s' must be one of: %s" % (facts["type"], ", ".join(REQUIRED)))
    if facts.get("locale") and facts["locale"] not in LOCALES:
        err("locale '%s' must be one of: %s" % (facts["locale"], ", ".join(LOCALES)))
    if facts.get("visibility") not in (None, "public", "private"):
        err("visibility must be 'public' or 'private'")
    lic = facts.get("license")
    text(lic if isinstance(lic, dict) else {}, "spdx", "license.spdx")

    needs_status = facts.get("type") not in NO_STATUS_TYPES
    status = facts.get("status")
    if status is not None or needs_status:
        if not isinstance(status, dict):
            err("'status' is required: stage, summary, verified_on")
        else:
            for key in ("stage", "summary", "verified_on"):
                text(status, key, "status." + key)
            day = parse_date(status.get("verified_on"))
            if status.get("verified_on") and not day:
                err("status.verified_on must be a real date as YYYY-MM-DD")
            elif day and day > today + datetime.timedelta(days=1):
                err("status.verified_on is in the future")
    ledger = facts.get("ledger")
    if ledger is not None or needs_status:
        if not isinstance(ledger, dict):
            err("'ledger' is required: works, not_yet, wont")
        else:
            for key in ("works", "not_yet", "wont"):
                if not isinstance(ledger.get(key), list):
                    err("ledger.%s must be a list (empty is fine)" % key)
                    continue
                for entry, _ in ledger_entries(ledger[key]):
                    if not entry.strip() or "fill:" in entry:
                        err("ledger.%s has an empty or placeholder entry" % key)
    return out


def find_readmes(root):
    """The root README plus every nested README that carries the standard marker."""
    found = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        if "README.md" not in files:
            continue
        path = os.path.join(dirpath, "README.md")
        if os.path.abspath(dirpath) == os.path.abspath(root):
            found.insert(0, path)
            continue
        with open(path, "rb") as f:
            first = f.read(200).decode("utf-8-sig", "ignore").split("\n")[0].strip()
        if MARKER_RE.match(first):
            found.append(path)
    return found

#!/usr/bin/env python3
"""Deterministic checks for the files the exam-revision-* skills produce.

Usage:
  check_revision_output.py --type TYPE FILE [--profile PROFILE.md]
                           [--source SRC ...] [--images-dir DIR]

TYPE is one of: notes, revision-notes, recap, anki, marp.

--profile     the study repository's Revision-Subject-Profile.md. Enables the
              subject leakage check and the Anki deck name check.
--source      a file the output was built from (notes, sheets, or a recap).
              The output may not claim a later currency date than its
              earliest source. Repeat for each source.
--images-dir  folder holding images for an Anki deck (default: images/ beside
              the deck).

Exit codes: 0 no errors (warnings may be printed), 1 errors found,
2 usage error or unreadable input.

The script checks form, not truth. Passing it does not mean the facts are
right, the syllabus is covered, or the material fits the brief: the skills
pair it with a self-review step for that.
"""

import argparse
import datetime as dt
import glob
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILES_DIR = os.path.join(os.path.dirname(HERE), "references", "profiles")

MAX_W, MAX_H = 600, 750
MONTHS = ("January February March April May June July August September "
          "October November December").split()
MONTH_RE = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"

CURRENCY_RE = re.compile(
    r"^\*\*Currency:\*\* Time-sensitive facts in this (note|sheet|recap|deck) "
    r"are current at (\d{1,2} [A-Z][a-z]+ \d{4})\.$")
CURRENCY_ANY_RE = re.compile(r"current at (\d{1,2} [A-Z][a-z]+ \d{4})")
CURRENT_TAG_RE = re.compile(r"\bCurrent_(\d{4})_(\d{2})_(\d{2})\b")

PAST_PAPER_RES = [
    (re.compile(rf"\b{MONTH_RE}\s+(?:19|20)\d\d\s+(?:paper|sitting|exam|Q\d)", re.I), "paper date or sitting"),
    (re.compile(rf"\b(?:paper|sitting)s?\s+(?:of\s+|in\s+)?{MONTH_RE}\s+(?:19|20)\d\d", re.I), "paper date or sitting"),
    (re.compile(r"(?<![\w-])Q\d{1,2}[a-z]?(?:\([a-z0-9]+\))*(?![\w-])"), "question number"),
    (re.compile(r"\bacross\s+(?:\w+\s+)?papers\b", re.I), "past-paper framing"),
    (re.compile(r"\b(?:asked in|asked twice|most examinable|most repeated|highest[- ]value|worth knowing|past papers?)\b", re.I), "exam-weighting or past-paper framing"),
]
MARKS_RE = re.compile(r"\(\s*\d+\s*marks?\s*\)", re.I)
STALE_RE = re.compile(r"\b(?:volatile|re-?check before the exam|verify (?:this )?in the final week|verify this before sitting|check which source to quote)\b", re.I)
DASH_RE = re.compile("[–—]")
RANGE_RE = re.compile(r"(?<![\w/.:#-])\d+(?:\.\d+)?-\d+(?:\.\d+)?(?![\w/-])")
MD_IMG_RE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HTML_IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
ATTR_RE = re.compile(r'(\w+)\s*=\s*"([^"]*)"')
SCAFFOLD_RE = re.compile(r"\b(?:what to focus on|important to remember|key recall|know (?:it )?cold|why this is here)\b|\bRecall:", re.I)


class Report:
    def __init__(self, path):
        self.path = path
        self.errors = []
        self.warnings = []

    def error(self, line, msg):
        self.errors.append((line, msg))

    def warn(self, line, msg):
        self.warnings.append((line, msg))

    def emit(self):
        for kind, items in (("ERROR", self.errors), ("WARN", self.warnings)):
            for line, msg in sorted(items, key=lambda x: (x[0] or 0)):
                loc = f"{self.path}:{line}" if line else self.path
                print(f"{kind} {loc}: {msg}")
        print(f"{len(self.errors)} error(s), {len(self.warnings)} warning(s)")
        return 1 if self.errors else 0


# ---------- helpers ----------

def parse_profile(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    if not m:
        raise ValueError(f"{path}: no front matter block")
    data, key = {}, None
    for raw in m.group(1).splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        item = re.match(r"^\s+-\s+(.*)$", raw)
        if item and key:
            if not isinstance(data.get(key), list):
                data[key] = []
            data[key].append(item.group(1).strip().strip('"'))
            continue
        k, _, v = raw.partition(":")
        key = k.strip()
        v = v.strip().strip('"')
        data[key] = v if v else []
    return data


def term_regex(term):
    term = term.strip()
    prefix = term.endswith("*")
    body = re.escape(term.rstrip("*")).replace(r"\ ", r"\s+")
    tail = r"\w*" if prefix else r"\b"
    flags = 0 if term.rstrip("*").isupper() else re.I
    return re.compile(rf"(?<![\w-]){body}{tail}", flags)


def leak_terms(profile):
    active_subject = (profile.get("subject") or "").strip().lower()
    own = {t.lower() for t in as_list(profile.get("leak_check_terms"))}
    allowed = {t.lower() for t in as_list(profile.get("allow_terms"))}
    terms = []
    for p in sorted(glob.glob(os.path.join(PROFILES_DIR, "*.md"))):
        try:
            other = parse_profile(p)
        except (OSError, ValueError):
            continue
        if (other.get("subject") or "").strip().lower() == active_subject:
            continue
        for t in as_list(other.get("leak_check_terms")):
            if t.lower() not in own and t.lower() not in allowed:
                terms.append((t, term_regex(t), other.get("subject")))
    return terms


def as_list(v):
    if isinstance(v, list):
        return v
    if not v or str(v).lower() == "none":
        return []
    return [v]


def parse_date(s):
    try:
        d, mon, y = s.split()
        return dt.date(int(y), MONTHS.index(mon) + 1, int(d))
    except (ValueError, IndexError):
        return None


def source_dates(paths, rep):
    dates = []
    for p in paths:
        try:
            with open(p, encoding="utf-8") as fh:
                text = fh.read()
        except OSError as exc:
            rep.error(None, f"cannot read source {p}: {exc}")
            continue
        for m in CURRENCY_ANY_RE.finditer(text):
            d = parse_date(m.group(1))
            if d:
                dates.append((d, p))
        for m in CURRENT_TAG_RE.finditer(text):
            dates.append((dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), p))
    return dates


def image_size(path):
    """Return (width, height) for PNG, GIF, or JPEG, else None."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(26)
            if head[:8] == b"\x89PNG\r\n\x1a\n":
                return struct.unpack(">II", head[16:24])
            if head[:6] in (b"GIF87a", b"GIF89a"):
                return struct.unpack("<HH", head[6:10])
            if head[:2] == b"\xff\xd8":
                fh.seek(2)
                while True:
                    b = fh.read(1)
                    while b and b != b"\xff":
                        b = fh.read(1)
                    while b == b"\xff":
                        b = fh.read(1)
                    if not b:
                        return None
                    marker = b[0]
                    if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                        continue
                    seglen = struct.unpack(">H", fh.read(2))[0]
                    if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                        fh.read(1)
                        h, w = struct.unpack(">HH", fh.read(4))
                        return (w, h)
                    fh.seek(seglen - 2, 1)
    except (OSError, struct.error):
        return None
    return None


def prose_lines(lines):
    """Yield (lineno, line) outside fenced code blocks."""
    fence = False
    for i, line in enumerate(lines, 1):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if not fence:
            yield i, line


def strip_urls(line):
    return re.sub(r"https?://\S+|\]\([^)]*\)|src=\"[^\"]*\"|href=\"[^\"]*\"", " ", line)


# ---------- shared checks ----------

def check_common(lines, rep, allow_marks=False, paper_cutoff=None, leaks=()):
    for i, line in prose_lines(lines):
        text = strip_urls(line)
        if DASH_RE.search(line):
            rep.error(i, "en dash or em dash")
        if STALE_RE.search(text):
            rep.error(i, "old-standard wording (volatile, re-check, or check which source to quote)")
        in_appendix = paper_cutoff is not None and i >= paper_cutoff
        if not in_appendix:
            for rx, label in PAST_PAPER_RES:
                if rx.search(text):
                    rep.error(i, f"{label}: {rx.search(text).group(0)!r}")
            if not allow_marks and MARKS_RE.search(text):
                rep.error(i, f"mark allocation: {MARKS_RE.search(text).group(0)!r}")
        if ";" in text and not text.lstrip().startswith("|") and "&" not in text:
            rep.warn(i, "semicolon in prose (prefer two sentences or a comma and conjunction)")
        if RANGE_RE.search(text) and not in_appendix:
            rep.warn(i, f"hyphen used for a range: {RANGE_RE.search(text).group(0)!r} (write '5 to 8')")
        for term, rx, subject in leaks:
            m = rx.search(text)
            if m:
                rep.error(i, f"term from another subject ({subject}): {m.group(0)!r}")


def check_currency(lines, rep, sources, noun=None, where=None):
    found = []
    for i, line in prose_lines(lines):
        s = line.strip()
        if noun == "deck":
            m = re.search(r"Time-sensitive facts in this deck are current at (\d{1,2} [A-Z][a-z]+ \d{4})\.", s)
            if m:
                found.append((i, parse_date(m.group(1))))
                if not found[-1][1]:
                    rep.error(i, f"currency date is not a real date: {m.group(1)!r}")
            elif "current at" in s.lower():
                rep.error(i, "currency line should read 'Time-sensitive facts in this deck are current at <d Month yyyy>.'")
            continue
        if "currency" in s.lower() and s.startswith("**"):
            m = CURRENCY_RE.match(s)
            if not m:
                rep.error(i, "currency line is not in the standard form "
                             "'**Currency:** Time-sensitive facts in this <noun> are current at <d Month yyyy>.'")
                continue
            if noun and m.group(1) != noun:
                rep.error(i, f"currency line should say 'in this {noun}'")
            d = parse_date(m.group(2))
            if not d:
                rep.error(i, f"currency date is not a real date: {m.group(2)!r}")
            found.append((i, d))
    if len(found) > 1:
        rep.error(found[1][0], "more than one currency line")
    if where and found and found[0][0] != where:
        rep.error(found[0][0], f"currency line is in the wrong place (expected line {where})")
    check_against_sources([d for _, d in found if d], rep, sources, found[0][0] if found else None)
    return found


def check_against_sources(dates, rep, sources, line):
    if not sources:
        return
    sdates = source_dates(sources, rep)
    if not sdates:
        if dates:
            rep.warn(line, "the output has a currency date but none of its sources do: "
                           "check every time-sensitive fact was verified when this file was written")
        return
    earliest, src = min(sdates)
    for d in dates:
        if d > earliest:
            rep.error(line, f"claims currency at {d:%-d %B %Y}, later than its source "
                            f"{os.path.basename(src)} ({earliest:%-d %B %Y}). A derived output is only as current as its oldest source")
    if not dates:
        rep.warn(None, f"sources carry a currency date ({earliest:%-d %B %Y}) but this output has none: "
                       "confirm it holds no time-sensitive facts")


NUM_RE = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*(?![\w])")


def trace_numbers(items, rep, sources):
    """Warn about numbers in the output that appear in none of its sources.

    items is a list of (line number, text). Only runs when sources are given.
    """
    if not sources:
        return
    corpus = ""
    for p in sources:
        try:
            with open(p, encoding="utf-8") as fh:
                corpus += fh.read() + "\n"
        except OSError:
            return
    known = set(NUM_RE.findall(corpus))
    for i, text in items:
        text = CURRENCY_ANY_RE.sub(" ", strip_urls(text))
        text = re.sub(r"<[^>]+>", " ", text)
        for n in NUM_RE.findall(text):
            if len(n.replace(",", "").replace(".", "")) < 2 or n in known:
                continue
            rep.warn(i, f"the value {n} appears in none of the source files: check it is in the notes")


def provenance_text(img_dir):
    p = os.path.join(img_dir, "PROVENANCE.md")
    try:
        with open(p, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return None


def check_images(lines, rep, base, size_cap=True, allow_third_party=False, forbid_regions=()):
    count = 0
    for i, line in prose_lines(lines):
        refs = [(m.group(1), None) for m in MD_IMG_RE.finditer(line)]
        for tag in HTML_IMG_RE.findall(line):
            attrs = dict((k.lower(), v) for k, v in ATTR_RE.findall(tag))
            if "src" in attrs:
                refs.append((attrs["src"], attrs))
        for src, attrs in refs:
            count += 1
            for lo, hi, label in forbid_regions:
                if lo <= i < hi:
                    rep.error(i, f"image inside the {label}")
            if re.match(r"https?://", src):
                rep.error(i, f"image is a web address, not a local file: {src}")
                continue
            if "third-party/" in src and not allow_third_party:
                rep.error(i, f"third-party image used outside the deck: {src}")
            path = os.path.normpath(os.path.join(base, src))
            if not os.path.isfile(path):
                rep.error(i, f"image file not found: {src}")
                continue
            prov = provenance_text(os.path.dirname(path)) or provenance_text(os.path.dirname(os.path.dirname(path)))
            if prov is None:
                rep.error(i, f"no PROVENANCE.md beside {src}")
            elif os.path.basename(src) not in prov:
                rep.error(i, f"{os.path.basename(src)} has no row in PROVENANCE.md")
            if not size_cap:
                continue
            size = image_size(path)
            if not size:
                if not src.lower().endswith(".svg"):
                    rep.warn(i, f"could not read the pixel size of {src}")
                continue
            w, h = size
            if attrs is None:
                dw, dh = w, h
            else:
                aw, ah = attrs.get("width"), attrs.get("height")
                if aw and ah:
                    rep.error(i, "set width or height on an image, not both, so its shape is kept")
                    continue
                try:
                    if aw:
                        dw = float(aw); dh = dw * h / w
                    elif ah:
                        dh = float(ah); dw = dh * w / h
                    else:
                        dw, dh = w, h
                except ValueError:
                    rep.error(i, f"width or height is not a plain number of pixels: {tag}")
                    continue
            if dw > MAX_W + 1 or dh > MAX_H + 1:
                scale = min(MAX_W / w, MAX_H / h)
                rep.error(i, f"{os.path.basename(src)} displays at {round(dw)} x {round(dh)} px, over the "
                             f"{MAX_W} x {MAX_H} cap. Use <img src=\"{src}\" alt=\"...\" width=\"{int(w * scale)}\">")
    return count


def headings(lines):
    out = []
    for i, line in prose_lines(lines):
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            out.append((i, len(m.group(1)), m.group(2).strip()))
    return out


def first_content(lines, after):
    for i in range(after, len(lines)):
        if lines[i].strip():
            return i + 1, lines[i]
    return None, None


# ---------- per type ----------

def check_notes(lines, rep, base, args, leaks):
    hs = headings(lines)
    if not lines or not lines[0].startswith("# "):
        rep.error(1, "the file must open with a '# ' title line")
    h2 = [h for h in hs if h[1] == 2]
    if not h2 or h2[0][2].lower() != "cover and recall":
        rep.error(h2[0][0] if h2 else None, "the first section must be '## Cover and recall'")
    else:
        ln, _ = first_content(lines, 1)
        if ln != h2[0][0]:
            rep.error(ln, "nothing may sit between the title and the cover-and-recall block")
        nxt = h2[1][0] if len(h2) > 1 else len(lines) + 1
        qs = [l for l in lines[h2[0][0]:nxt - 1] if re.match(r"^\d+\.\s", l)]
        if not 3 <= len(qs) <= 4:
            rep.warn(h2[0][0], f"cover and recall has {len(qs)} numbered questions (expected three or four)")
    if not any(re.match(r"1\.\s", h[2]) for h in h2):
        rep.error(None, "no '## 1. <topic>' section")
    for i, lvl, t in hs:
        if re.search(r"be (?:100% sure|certain)|^traps\b|volatile", t, re.I):
            rep.error(i, f"section belongs in the revision sheet or the old standard: {t!r}")
    n = len(lines)
    if not 100 <= n <= 320:
        rep.warn(None, f"{n} lines (a syllabus item normally runs to 120 to 250)")
    cover_end = h2[1][0] if len(h2) > 1 else 0
    check_common(lines, rep, leaks=leaks)
    cl = h2[0][0] if h2 else 0
    check_currency(lines, rep, args.source, noun="note")
    trace_numbers([(i, l) for i, l in prose_lines(lines) if not l.startswith("#")], rep, args.source)
    check_images(lines, rep, base, forbid_regions=[(cl, cover_end, "cover-and-recall block")] if cl and cover_end else [])


def check_revision_notes(lines, rep, base, args, leaks):
    hs = headings(lines)
    if not lines or not lines[0].startswith("# "):
        rep.error(1, "the file must open with a '# ' title line")
    titles = [h[2].lower() for h in hs if h[1] == 2]
    if "be certain" not in titles or "traps" not in titles:
        rep.error(None, "needs '## Be certain' and '## Traps' sections")
    elif titles.index("be certain") > titles.index("traps"):
        rep.error(None, "'## Be certain' must come before '## Traps'")
    for i, lvl, t in hs:
        if re.search(r"cover and recall|volatile|be 100% sure", t, re.I):
            rep.error(i, f"section not allowed on a revision sheet: {t!r}")
    section = None
    for i, line in prose_lines(lines):
        m = re.match(r"^##\s+(.*)$", line)
        if m:
            section = m.group(1).strip().lower()
            continue
        if section == "traps" and line.startswith("- "):
            if not re.search(r"\*\*Trap:\*\*.+→\s*\*\*Correct:\*\*.+\bbecause\b", line):
                rep.error(i, "trap must read '**Trap:** wrong → **Correct:** right, because reason.'")
        if section == "be certain" and line.startswith("- "):
            words = len(re.sub(r"[*_`]", "", line[2:]).split())
            if words > 30:
                rep.warn(i, f"Be certain bullet has {words} words (aim for about 25 at most)")
    ln, _ = first_content(lines, 1)
    check_common(lines, rep, leaks=leaks)
    check_currency(lines, rep, args.source, noun="sheet", where=ln if any(
        CURRENCY_RE.match(l.strip()) for l in lines) else None)
    trace_numbers([(i, l) for i, l in prose_lines(lines) if not l.startswith("#")], rep, args.source)
    n = check_images(lines, rep, base)
    if n > 2:
        rep.warn(None, f"{n} images (a revision sheet carries at most one or two)")


def check_recap(lines, rep, base, args, leaks):
    hs = headings(lines)
    if not lines or not lines[0].startswith("# "):
        rep.error(1, "the file must open with a '# ' title line")
    ln, line = first_content(lines, 1)
    if not line or not line.lstrip().startswith("|"):
        # allow a '## Syllabus coverage' heading directly followed by the table
        ok = False
        if line and re.match(r"^##\s+syllabus coverage", line, re.I):
            ln2, l2 = first_content(lines, ln)
            ok = bool(l2 and l2.lstrip().startswith("|"))
        if not ok:
            rep.error(ln, "the syllabus coverage table must come straight after the title")
    h2 = [h for h in hs if h[1] == 2]
    names = [h[2].lower() for h in h2]
    cover = next((h for h in h2 if "cover and recall" in h[2].lower()), None)
    if not cover:
        rep.error(None, "no cover-and-recall block")
    if not any("take away" in n or "takeaway" in n for n in names):
        rep.error(None, "no 'Take away' section")
    evidence = next((h for h in h2 if "evidence" in h[2].lower()), None)
    if evidence and h2[-1] != evidence:
        rep.error(evidence[0], "the past paper evidence table must be the last section")
    if not evidence:
        rep.warn(None, "no past paper evidence appendix (fine only if the subject has no past papers)")
    text = "\n".join(lines)
    opens, closes = text.count("<details>"), text.count("</details>")
    if opens == 0:
        rep.error(None, "no self-test answers in <details> blocks")
    elif opens != closes:
        rep.error(None, f"{opens} <details> but {closes} </details>")
    if not MARKS_RE.search(text):
        rep.warn(None, "no mark allocations on self-test questions")
    check_common(lines, rep, allow_marks=True, paper_cutoff=evidence[0] if evidence else None, leaks=leaks)
    check_currency(lines, rep, args.source, noun="recap")
    cut = evidence[0] if evidence else len(lines) + 1
    trace_numbers([(i, l) for i, l in prose_lines(lines) if not l.startswith("#") and i < cut], rep, args.source)
    regions = []
    if cover:
        nxt = next((h[0] for h in h2 if h[0] > cover[0]), len(lines) + 1)
        regions.append((cover[0], nxt, "cover-and-recall block"))
    if evidence:
        regions.append((evidence[0], len(lines) + 1, "past paper evidence table"))
    regions.append((1, cover[0] if cover else 1, "syllabus coverage table"))
    check_images(lines, rep, base, forbid_regions=regions)


ANKI_HEADER = ["#separator:Tab", None, "#tags column:3", "#deck column:4"]
FRONT_BAD = re.compile(r"\b(?:list|state the names of|give (?:two|three|four|five|six|seven|eight|\d+)|what are the (?:steps|stages)|describe the process)\b", re.I)


def check_anki(raw, rep, base, args, profile, leaks):
    if raw[:3] == b"\xef\xbb\xbf":
        rep.error(1, "file starts with a byte order mark")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        rep.error(None, "not valid UTF-8")
        return
    lines = text.splitlines()
    if len(lines) < 5:
        rep.error(None, "fewer than four header lines and one card")
        return
    html = lines[1].strip()
    for idx, want in enumerate(ANKI_HEADER):
        got = lines[idx].strip()
        if want is None:
            if got not in ("#html:true", "#html:false"):
                rep.error(2, "line 2 must be #html:true or #html:false")
        elif got != want:
            rep.error(idx + 1, f"header line {idx + 1} must be {want!r}")
    img_dir = args.images_dir or os.path.join(base, "images")
    prov = provenance_text(img_dir)
    decks, fronts, has_img = set(), {}, False
    backs_for_trace = []
    prefix_rx = None
    if profile and profile.get("file_prefix"):
        prefix_rx = re.compile("^" + re.escape(profile["file_prefix"]).replace(re.escape("<n>"), r"\w+") + "$")
    for i, line in enumerate(lines[4:], 5):
        if line.startswith("#"):
            continue
        fields = line.split("\t")
        if len(fields) != 4:
            rep.error(i, f"{len(fields)} fields (expected 4)")
            continue
        front, back, tags, deck = fields
        if any(not f.strip() for f in fields):
            rep.error(i, "empty field")
        if any(f.startswith('"') for f in fields):
            rep.error(i, "field starts with a quote")
        decks.add(deck)
        for f in (front, back):
            if re.search(r"(?<!\w)\*[^*\s][^*]*\*(?!\w)", f):
                rep.error(i, "markdown asterisks in a field")
            if DASH_RE.search(f):
                rep.error(i, "en dash or em dash")
            plain = re.sub(r"<img[^>]*>", " ", f)
            for rx, label in PAST_PAPER_RES:
                if rx.search(plain):
                    rep.error(i, f"{label}: {rx.search(plain).group(0)!r}")
            if MARKS_RE.search(plain):
                rep.error(i, "mark allocation in card text")
            if STALE_RE.search(plain):
                rep.error(i, "old-standard wording in card text")
            for term, rx, subject in leaks:
                if rx.search(plain):
                    rep.error(i, f"term from another subject ({subject}): {rx.search(plain).group(0)!r}")
        if FRONT_BAD.search(re.sub(r"<img[^>]*>", "", front)) and not front.lower().startswith("name one"):
            rep.error(i, f"front asks for more than one point: {front[:60]!r}")
        if re.search(r"(?:^|\s)1[.)]\s.*\s2[.)]\s", back) or ";" in back:
            rep.error(i, "back holds a list (numbered or semicolon separated)")
        if len(back.split()) > 25:
            rep.warn(i, f"back has {len(back.split())} words: is it one point?")
        for tag in HTML_IMG_RE.findall(front + back):
            has_img = True
            src = dict((k.lower(), v) for k, v in ATTR_RE.findall(tag)).get("src", "")
            if "/" in src or "\\" in src:
                rep.error(i, f"img src must be a plain filename: {src}")
            elif not os.path.isfile(os.path.join(img_dir, src)):
                rep.error(i, f"image not found in {img_dir}: {src}")
            elif prov is None or src not in prov:
                rep.error(i, f"{src} has no row in PROVENANCE.md")
            if "third-party" in src:
                rep.error(i, "third-party image on a card")
        tag_list = tags.split()
        if prefix_rx and tag_list and not prefix_rx.match(tag_list[0]):
            rep.warn(i, f"first tag {tag_list[0]!r} does not match the unit prefix {profile['file_prefix']!r}")
        for m in re.finditer(r"\bCurrent_\S*", tags):
            if not CURRENT_TAG_RE.fullmatch(m.group(0)):
                rep.error(i, f"bad currency tag {m.group(0)!r} (use Current_YYYY_MM_DD)")
        if re.search(r"\bVolatile\b", tags, re.I):
            rep.error(i, "Volatile tag (use Current_YYYY_MM_DD)")
        fronts.setdefault(front, []).append((i, back))
        backs_for_trace.append((i, back))
    if has_img and html != "#html:true":
        rep.error(2, "deck has images but says #html:false")
    if not has_img and html == "#html:true" and "<i>" not in text:
        rep.warn(2, "#html:true but no images or italics: plain-text decks use #html:false")
    if len(decks) > 1:
        rep.error(None, f"more than one deck name in column 4: {sorted(decks)}")
    if profile and profile.get("anki_deck_name") and decks:
        pat = re.escape(profile["anki_deck_name"]).replace(re.escape("<n>"), r".+")
        for d in decks:
            if not re.fullmatch(pat, d):
                rep.error(None, f"deck name {d!r} does not follow the profile's {profile['anki_deck_name']!r}")
    for front, rows in fronts.items():
        if len(rows) > 1:
            backs = [b for _, b in rows]
            if front.lower().startswith("name one") and len(set(backs)) == len(backs):
                rep.warn(rows[0][0], f"intentional 'Name one' duplicate, report it: {front[:50]!r}")
            else:
                rep.error(rows[1][0], f"duplicate front: {front[:50]!r}")
    tag_dates = [dt.date(int(a), int(b), int(c)) for a, b, c in CURRENT_TAG_RE.findall(text)]
    check_against_sources(sorted(set(tag_dates)), rep, args.source, None)
    trace_numbers(backs_for_trace, rep, args.source)
    print(f"cards: {sum(len(r) for r in fronts.values())}")


def check_marp(lines, rep, base, args, leaks):
    text = "\n".join(lines)
    if not re.match(r"---\n(?:.*\n)*?marp:\s*true", text):
        rep.error(1, "front matter must contain 'marp: true'")
    for i, line in prose_lines(lines):
        if re.search(r"<iframe", line, re.I):
            rep.error(i, "<iframe> video (use a linked thumbnail)")
        for href in re.findall(r'<a\s[^>]*href="([^"]*)"', line, re.I):
            if not re.match(r"https?://", href):
                rep.error(i, f"link to a local file: {href}")
        if SCAFFOLD_RE.search(strip_urls(line)):
            rep.error(i, f"scaffolding label: {SCAFFOLD_RE.search(line).group(0)!r}")
        m = re.match(r"^#{1,2}\s+(.*)$", line)
        if m:
            t = m.group(1)
            if re.match(r"(?:this|these|the next|next|continued)\b", t, re.I):
                rep.warn(i, f"title points back to another slide: {t!r}")
            if re.search(r"\btake ?away\b", t, re.I):
                rep.error(i, f"slide titled as a take away: {t!r}")
        for thumb in re.findall(r'<a\s[^>]*href="https?://(?:www\.)?(?:youtube\.com|youtu\.be)[^"]*"[^>]*>\s*<img[^>]*src="([^"]*)"', line, re.I):
            if "third-party/" not in thumb:
                rep.error(i, f"video thumbnail outside images/third-party/: {thumb}")
    check_common(lines, rep, leaks=leaks)
    check_currency(lines, rep, args.source, noun="deck")
    body = [(i, l) for i, l in prose_lines(lines) if not l.startswith("#") and not l.startswith("<!--")]
    trace_numbers(body[3:], rep, args.source)
    check_images(lines, rep, base, size_cap=False, allow_third_party=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--type", required=True, choices=["notes", "revision-notes", "recap", "anki", "marp"])
    ap.add_argument("file")
    ap.add_argument("--profile")
    ap.add_argument("--source", action="append", default=[])
    ap.add_argument("--images-dir")
    args = ap.parse_args()
    try:
        with open(args.file, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        print(f"cannot read {args.file}: {exc}", file=sys.stderr)
        return 2
    profile, leaks = None, []
    if args.profile:
        try:
            profile = parse_profile(args.profile)
        except (OSError, ValueError) as exc:
            print(f"cannot read profile: {exc}", file=sys.stderr)
            return 2
        leaks = leak_terms(profile)
    rep = Report(args.file)
    if not profile:
        rep.warn(None, "no --profile given, so subject leakage was not checked")
    base = os.path.dirname(os.path.abspath(args.file))
    if args.type == "anki":
        check_anki(raw, rep, base, args, profile, leaks)
    else:
        try:
            lines = raw.decode("utf-8").splitlines()
        except UnicodeDecodeError:
            print(f"{args.file} is not valid UTF-8", file=sys.stderr)
            return 2
        {"notes": check_notes, "revision-notes": check_revision_notes,
         "recap": check_recap, "marp": check_marp}[args.type](lines, rep, base, args, leaks)
    return rep.emit()


if __name__ == "__main__":
    sys.exit(main())

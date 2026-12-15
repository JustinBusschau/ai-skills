#!/usr/bin/env python3
"""Convert slides of a Marp deck made by this skill into Google Slides batchUpdate requests.

Usage:
  python3 -I -B marp_to_slides.py <deck.md> --profile <deck>.gslides.json --out <dir>
                               [--slides 3-12,15] [--include-title] [--include-closing]
                               [--list-page-refs] [--page-refs 1,3|all]

Writes <dir>/batch-NN.json (request lists to send in order) and <dir>/manifest.json
(what each Marp slide became, with warnings to act on). Nothing is sent: Claude sends the
batches through the Google Slides connector after check_requests.py passes.
"""
import argparse
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slides_lib import (Batch, Page, ProfileError, load_profile, rich, plain, est_height, est_lines,  # noqa: E402
                        longest_word, render_diagram, split_batches, created_geometry, EMU, PAD_X, PAD_Y, LINE_H)
import diagrams  # noqa: E402

# Marp font sizes relative to body text, taken from assets/base.css
REL = {"body": 1.0, "lead": 1.0, "h3": 1.07, "note": 0.97, "caption": 0.93, "footnote": 0.75,
       "t-md": 0.9, "t-sm": 0.8, "t-xs": 0.75, "card": 0.85}
GAP = 7.0          # points between blocks
COL_GAP = 20.0     # points between columns



# ------------------------------------------------------------------ parsing
def split_slides(md):
    md = re.sub(r"^---\n.*?\n---\n", "", md, count=1, flags=re.S)       # front matter
    md = re.sub(r"<style>.*?</style>", "", md, flags=re.S)
    return [s for s in re.split(r"\n---\n", md)]


def slide_class(src):
    m = re.search(r"<!--\s*_class:\s*([^>]*?)\s*-->", src)
    return m.group(1).split() if m else []


PAGE_REF = re.compile(r"\b[Pp]ages? \d+(?:(?:,\s*|\s+and\s+|\s+to\s+)\d+)*")
COMMENT = re.compile(r"(<!--.*?-->)", re.S)


def _ref_spans(slides):
    """(slide index, part index, match) for every 'page N' reference outside speaker notes."""
    for si, src in enumerate(slides):
        for pi, part in enumerate(COMMENT.split(src)):
            if pi % 2 == 0:
                for m in PAGE_REF.finditer(part):
                    yield si, pi, m


def page_refs(slides):
    """Every 'page N' reference in the slides, numbered in order, with the text around it, so the
    user can say which ones point at this deck (and should move) and which cite another document."""
    out = []
    for n, (si, pi, m) in enumerate(_ref_spans(slides), 1):
        part = COMMENT.split(slides[si])[pi]
        ctx = part[max(0, m.start() - 40):m.end() + 40].replace("\n", " ").strip()
        out.append({"n": n, "slide": si + 1, "ref": m.group(0), "context": ctx})
    return out


def ref_numbers(ref):
    return [int(x) for x in re.findall(r"\d+", ref)]


def shift_page_refs(slides, new_number, chosen):
    """Renumber the chosen references (numbers from page_refs, or 'all') with new_number(page)."""
    picks = {}
    for n, (si, pi, m) in enumerate(_ref_spans(slides), 1):
        if chosen == "all" or n in chosen:
            picks.setdefault((si, pi), []).append(m)
    out = list(slides)
    for si in {k[0] for k in picks}:
        parts = COMMENT.split(out[si])
        for pi, part in enumerate(parts):
            for m in reversed(picks.get((si, pi), [])):
                new = re.sub(r"\d+", lambda d: str(new_number(int(d.group(0)))), m.group(0))
                part = part[:m.start()] + new + part[m.end():]
            parts[pi] = part
        out[si] = "".join(parts)
    return out


def dropped_formatting(src):
    """Warnings for formatting the export cannot keep: link targets and italics."""
    src = COMMENT.sub("", src)
    out = []
    links = re.findall(r"(?<!!)\[[^\]]+\]\(([^)\s]+)", src) + re.findall(r'<a\s[^>]*href="([^"]+)"', src)
    links += AUTOLINK.findall(src)
    links = [u for u in links if not re.search(r"\.(svg|png|jpe?g|gif)$", u, re.I)]
    if links:
        out.append("link targets dropped (the text stays, the link does not): " + ", ".join(links))
    if STAR_ITALIC.search(src) or UNDERSCORE_ITALIC.search(src) or re.search(r"<(em|i)>", src):
        out.append("italic text becomes plain text")
    if STRIKE.search(src) or re.search(r"<(s|del)>", src):
        out.append("strikethrough text becomes plain text")
    return out


# Only real HTML tags are removed, so text such as "<200 ms" or "a < b > c" survives.
TAG = re.compile(r"</?(?:div|span|p|br|strong|b|em|i|u|s|del|ins|small|big|sup|sub|a|img|mark|code|kbd|"
                 r"li|ul|ol|section|header|footer|figure|figcaption|blockquote|h[1-6])\b[^<>]*>", re.I)
AUTOLINK = re.compile(r"<((?:https?|mailto):[^<>\s]+)>")
UNDERSCORE_ITALIC = re.compile(r"(?<![\w_])_(?!_)([^_\n]+?)_(?![\w_])")
STAR_ITALIC = re.compile(r"(?<![*\w])\*(?!\*)([^*\n]+)\*(?!\*)")
STRIKE = re.compile(r"~~(.+?)~~")


def inline(text):
    """Markdown and HTML inline text to the '**bold**' markup slides_lib.rich understands."""
    text = re.sub(r"<br\s*/?>", "\u000b", text)
    text = re.sub(r"<(strong|b)>(.*?)</\1>", r"**\2**", text)
    text = AUTOLINK.sub(r"\1", text)                                  # an autolink keeps its address
    text = TAG.sub("", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)            # links keep their text
    text = re.sub(r"(?<![\w_])__(?!_)(.+?)__(?![\w_])", r"**\1**", text)
    text = STAR_ITALIC.sub(r"\1", text)                               # italics become plain text
    text = UNDERSCORE_ITALIC.sub(r"\1", text)
    text = STRIKE.sub(r"\1", text)
    text = html.unescape(text).replace("`", "")
    return text


def parse_table(lines):
    rows = []
    for l in lines:
        if re.match(r"^\|[-| :]+\|$", l.strip()):
            continue
        rows.append([c.strip() for c in l.strip().strip("|").split("|")])
    n = max(len(r) for r in rows)
    return [r + [""] * (n - len(r)) for r in rows]


def take_div(lines, i):
    """Return the lines inside the <div> opened on line i, and the index after its </div>."""
    depth, j, inner = 0, i, []
    while j < len(lines):
        t = lines[j]
        depth += len(re.findall(r"<div\b", t)) - len(re.findall(r"</div>", t))
        if j > i:
            if depth <= 0:
                last = t.replace("</div>", "", 1) if t.strip() != "</div>" else ""
                if last.strip():
                    inner.append(last)
                return inner, j + 1
            inner.append(t)
        elif depth <= 0:          # opened and closed on one line
            return [re.sub(r"^\s*<div[^>]*>|</div>\s*$", "", t)], j + 1
        j += 1
    return inner, j


def parse_blocks(lines, size_class=None):
    blocks, i = [], 0
    while i < len(lines):
        l = lines[i]
        s = l.strip()
        if not s:
            i += 1
            continue
        m = re.match(r'<div class="([^"]*)"', s)
        if m:
            cls = m.group(1).split()
            inner, nxt = take_div(lines, i)
            text = " ".join(x.strip() for x in inner if x.strip())
            if cls[0] in ("t-xs", "t-sm", "t-md"):
                blocks += parse_blocks(inner, cls[0])
            elif cls[0] in ("lead", "caption", "footnote", "kicker", "meta", "sub", "num"):
                blocks.append({"t": cls[0] if cls[0] in REL else "lead", "text": text, "cls": cls[0]})
            elif cls[0] == "note":
                blocks.append({"t": "note", "text": text})
            elif cls[0] == "cols":
                cols, k = [], 0
                while k < len(inner):
                    if inner[k].strip().startswith("<div"):
                        sub, k2 = take_div(inner, k)
                        tag = inner[k].strip()
                        cols.append(parse_blocks(sub) if tag == "<div>" else parse_blocks(inner[k:k2]))
                        k = k2
                    else:
                        k += 1
                weights = [1.0] * max(1, len(cols))
                if "right-narrow" in cls:
                    weights = [1.15, 0.85]
                if "left-narrow" in cls:
                    weights = [0.85, 1.15]
                blocks.append({"t": "cols", "weights": weights[:len(cols)], "cols": cols})
            elif cls[0] == "fig":
                src = re.search(r'src="([^"]+)"', "\n".join(lines[i:nxt]))
                mi = re.search(r"!\[[^\]]*\]\(([^)\s]+)", "\n".join(lines[i:nxt]))
                blocks.append({"t": "fig", "src": (src or mi).group(1) if (src or mi) else "",
                               "short": "short" in cls})
            elif cls[0] == "cards":
                cards = re.findall(r'<div class="head">(.*?)</div>\s*<div class="body">(.*?)</div>', text, re.S)
                blocks.append({"t": "cards", "cards": cards})
            elif cls[0] in ("flow", "sources"):
                blocks += parse_blocks(inner, "t-sm" if cls[0] == "sources" else size_class)
            else:
                blocks += parse_blocks(inner, size_class)
            i = nxt
            continue
        if s.startswith("<div") or s == "</div>":
            i += 1
            continue
        mi = re.match(r"!\[[^\]]*\]\(([^)\s]+)", s)
        if mi:
            blocks.append({"t": "fig", "src": mi.group(1), "short": False})
            i += 1
            continue
        if s.startswith("<img"):
            src = re.search(r'src="([^"]+)"', s)
            blocks.append({"t": "fig", "src": src.group(1) if src else "", "short": False})
            i += 1
            continue
        if s.startswith("```"):
            j, code = i + 1, []
            while j < len(lines) and not lines[j].strip().startswith("```"):
                code.append(lines[j])
                j += 1
            blocks.append({"t": "code", "text": "\n".join(code)})
            i = j + 1
            continue
        if re.match(r"^#{2,4} ", s):
            blocks.append({"t": "h3", "text": re.sub(r"^#+ ", "", s)})
            i += 1
            continue
        if s.startswith("|"):
            j, tl = i, []
            while j < len(lines) and lines[j].strip().startswith("|"):
                tl.append(lines[j])
                j += 1
            blocks.append({"t": "table", "size": size_class or "t-md", "rows": parse_table(tl)})
            i = j
            continue
        if re.match(r"^\s*([-*]|\d+\.) ", l):
            items, j = [], i
            while j < len(lines) and (re.match(r"^\s*([-*]|\d+\.) ", lines[j])
                                      or (lines[j].startswith("  ") and lines[j].strip())):
                lvl = 1 if lines[j].startswith("  ") else 0
                items.append((lvl, re.sub(r"^\s*([-*]|\d+\.) ", "", lines[j]).strip()))
                j += 1
            blocks.append({"t": "bullets", "items": items, "size": size_class})
            i = j
            continue
        blocks.append({"t": "para", "text": s, "size": size_class})
        i += 1
    return blocks


def parse_slide(src):
    cls = slide_class(src)
    src = re.sub(r"<!--.*?-->", "", src, flags=re.S)                  # speaker notes stay out
    src = re.sub(r"<style scoped>.*?</style>", "", src, flags=re.S)
    title, rest = None, []
    for l in src.split("\n"):
        if title is None and re.match(r"^#{1,2} ", l):
            title = re.sub(r"^#{1,2} ", "", l).strip()
        else:
            rest.append(l)
    return cls, title or "", parse_blocks(rest)


# ------------------------------------------------------------------ layout
class Layout:
    def __init__(self, profile, deck_dir):
        self.p, self.dir = profile, deck_dir
        self.base = profile["body_style"]["size_pt"]
        self.cw = profile["char_width_em"]
        self.mins = profile["min_size_pt"]

    def size(self, kind, scale):
        floor = self.mins["table"] if kind.startswith("t-") else self.mins["body"]
        return max(floor, round(self.base * REL[kind] * scale, 2))

    def paras(self, text):
        return rich(inline(text))

    def h(self, b, w, scale):
        """Estimated height of a block in points at this width and scale."""
        t = b["t"]
        if t in ("lead", "para", "caption", "footnote", "code"):
            k = t if t in REL else (b.get("size") or "body")
            sz = self.size(k if k in REL else "body", scale)
            return est_height(self.paras(b["text"]), w, sz, self.cw) + 2
        if t == "h3":
            return self.size("h3", scale) * LINE_H + 3
        if t == "note":
            sz = self.size("note", scale)
            return est_height(self.paras(b["text"]), w - 2 * PAD_X - 4, sz, self.cw) + 2 * 3.6 + 6
        if t == "bullets":
            sz = self.size(b.get("size") or "body", scale)
            tot = 0
            for lvl, it in b["items"]:
                tot += est_height(self.paras(it), w - 14 - 12 * lvl, sz, self.cw) + 2
            return tot
        if t == "table":
            sz = self.size(b["size"], scale)
            widths = self.col_widths(b["rows"], w, sz)
            tot = 0
            for r in b["rows"]:
                px, py = self.p.get("table_cell_padding_pt", [PAD_X, PAD_Y])
                tot += max(est_height(self.paras(c), cw - 2 * px, sz, self.cw) for c, cw in zip(r, widths)) + 2 * py + 1
            return tot
        if t == "cols":
            ws = self.col_ws(b, w)
            return max([self.stack(c, cw, scale)[0] for c, cw in zip(b["cols"], ws)] or [0])
        if t == "cards":
            sz = self.size("card", scale)
            cw = (w - COL_GAP * (len(b["cards"]) - 1)) / max(1, len(b["cards"]))
            return max([est_height(self.card_paras(c), cw - 2 * PAD_X, sz, self.cw) + 2 * PAD_Y + 4
                        for c in b["cards"]] or [0])
        if t == "fig":
            return 0              # figures take what is left (see stack)
        return 0

    def card_paras(self, card):
        head, body = card
        body = re.sub(r"<li>", "\n• ", body)
        return self.paras("**" + TAG.sub("", head) + "**\n" + body)

    def col_ws(self, b, w):
        tot = sum(b["weights"])
        avail = w - COL_GAP * (len(b["cols"]) - 1)
        return [avail * x / tot for x in b["weights"]]

    def stack(self, blocks, w, scale):
        fixed = sum(self.h(b, w, scale) for b in blocks) + GAP * max(0, len(blocks) - 1)
        figs = sum(1 for b in blocks if b["t"] == "fig")
        return fixed, figs

    def col_widths(self, rows, width, size):
        nc = len(rows[0])
        lens, words = [0] * nc, [0] * nc
        for r in rows:
            for k, c in enumerate(r):
                t = plain(self.paras(c))
                lens[k] = max(lens[k], len(t))
                words[k] = max([words[k]] + [len(x) for x in re.split(r"[\s\u000b]", t)])
        mins = [wd * size * (self.cw + 0.07) + 2 * PAD_X + 2 for wd in words]
        wts = [max(8, min(l, 160)) ** 0.75 for l in lens]
        out = [max(m, width * x / sum(wts)) for x, m in zip(wts, mins)]
        extra = sum(out) - width
        if extra > 0:
            flex = [i for i in range(nc) if out[i] > mins[i]]
            room = sum(out[i] - mins[i] for i in flex) or 1
            for i in flex:
                out[i] -= extra * (out[i] - mins[i]) / room
        return out


# ------------------------------------------------------------------ emitting
class SlideBuilder:
    def __init__(self, batch, profile, lay, sid, warnings):
        self.b, self.p, self.lay, self.sid = batch, profile, lay, sid
        self.page = Page(batch, sid, profile)
        self.warnings = warnings
        self.table_base = None
        self.header_colour = None

    def emit(self, blocks, x, y, w, h, scale):
        fixed, figs = self.lay.stack(blocks, w, scale)
        fig_h = max(60.0, (h - fixed) / figs) if figs else 0
        top = y
        for i, b in enumerate(blocks):
            bh = self.lay.h(b, w, scale)
            t = b["t"]
            if t == "note" and i == len(blocks) - 1 and len(blocks) > 1:
                y = max(y, top + h - bh)      # a closing note sits at the foot of the slide
            if t == "fig":
                bh = self.figure(b, x, y, w, fig_h)
            elif t in ("lead", "para", "caption", "footnote", "code"):
                k = t if t in ("lead", "caption", "footnote") else (b.get("size") or "body")
                k = k if k in REL else "body"
                st = self.p.get("lead_style", {}) if t == "lead" else {}
                self.page.text_box(x, y, w, bh, self.lay.paras(b["text"]), self.lay.size(k, scale),
                                   kind="table" if k.startswith("t-") else None,
                                   align="CENTER" if t == "caption" else "START",
                                   colour_name=st.get("colour", self.p["body_style"].get("colour", "text")),
                                   font="Courier New" if t == "code" else None)
            elif t == "h3":
                self.page.text_box(x, y, w, bh, self.lay.paras(b["text"]), self.lay.size("h3", scale),
                                   bold=True, colour_name=self.p.get("h3_colour", self.p["body_style"].get("colour", "text")))
            elif t == "note":
                self.page.shape("ROUND_RECTANGLE", x, y, w, bh, fill="note_fill", outline=None,
                                paras=self.lay.paras(b["text"]), size=self.lay.size("note", scale),
                                align="START", min_size=self.lay.mins["body"])
            elif t == "bullets":
                paras = []
                for lvl, it in b["items"]:
                    pp = self.lay.paras(it)
                    for q in pp:
                        q["level"] = lvl
                    first = pp[0]
                    first["runs"] = first["runs"]
                    paras.append({"runs": [r for q in pp for r in q["runs"]], "level": lvl})
                oid = self.page.text_box(x, y, w, bh, paras, self.lay.size(b.get("size") or "body", scale),
                                         kind="table" if (b.get("size") or "").startswith("t-") else None,
                                         bullets=True, colour_name=self.p["body_style"].get("colour", "text"),
                                         para_gap=2)
            elif t == "table":
                self.table(b, x, y, w, self.lay.size(b["size"], scale))
            elif t == "cols":
                cx = x
                for c, cw in zip(b["cols"], self.lay.col_ws(b, w)):
                    self.emit(c, cx, y, cw, h, scale)
                    cx += cw + COL_GAP
            elif t == "cards":
                n = len(b["cards"])
                cw = (w - COL_GAP * (n - 1)) / max(1, n)
                for k, card in enumerate(b["cards"]):
                    self.page.shape("ROUND_RECTANGLE", x + k * (cw + COL_GAP), y, cw, bh, fill="note_fill",
                                    outline="outline", paras=self.lay.card_paras(card),
                                    size=self.lay.size("card", scale), align="START", valign="TOP")
            y += bh + GAP
        return y

    def figure(self, b, x, y, w, h):
        src = b["src"]
        path = os.path.normpath(os.path.join(self.lay.dir, src)) if src else ""
        stem, ext = os.path.splitext(path)
        mmd, svg_text = None, None
        if os.path.exists(stem + ".mmd"):
            with open(stem + ".mmd") as f:
                mmd = f.read()
        if os.path.exists(stem + ".svg"):
            with open(stem + ".svg") as f:
                svg_text = f.read()
        try:
            if mmd is not None:
                kind = diagrams.kind_of(mmd)
                if kind == "sequence":
                    prims, W, H, notes = diagrams.sequence(mmd)
                elif kind == "flowchart":
                    if svg_text is None:
                        raise diagrams.Unsupported("no rendered SVG beside the .mmd; run render.sh first")
                    prims, W, H, notes = diagrams.flowchart(mmd, svg_text)
                else:
                    raise diagrams.Unsupported(f"Mermaid {kind} diagrams are not converted")
            elif svg_text is not None:
                prims, W, H, notes = diagrams.print_svg(svg_text)
            else:
                raise diagrams.Unsupported("not a diagram this export can redraw")
        except diagrams.Unsupported as e:
            self.placeholder(src, x, y, w, min(h, w * 0.45), str(e))
            return min(h, w * 0.45)
        dh = min(h, w * H / W)
        render_diagram(self.page, prims, W, H, x, y, w, dh)
        for n in notes:
            self.warnings.append(f"{src}: {n}")
        self.warnings += [f"{src}: {m}" for m in self.page.warnings]
        self.page.warnings = []
        return dh

    def placeholder(self, src, x, y, w, h, why):
        self.page.shape("RECTANGLE", x, y, w, h, fill="fig_fill", outline=None,
                        paras=rich(f"[Insert figure: {src or 'missing source'}]"), size=self.lay.base)
        self.warnings.append(f"placeholder for {src or 'a figure with no source'}: {why}")

    def table(self, b, x, y, w, size):
        rows = b["rows"]
        nr, nc = len(rows), len(rows[0])
        widths = self.lay.col_widths(rows, w, size)
        if sum(widths) > w + 1:
            self.warnings.append(f"table columns need {sum(widths):.0f}pt but only {w:.0f}pt is free")
        R = self.page.req
        oid = self.b.new_id("tb")
        if self.table_base:
            R.append({"duplicateObject": {"objectId": self.table_base, "objectIds": {self.table_base: oid}}})
            if nr > 2:
                left = nr - 2
                while left > 0:
                    k = min(20, left)
                    R.append({"insertTableRows": {"tableObjectId": oid, "cellLocation": {"rowIndex": 1, "columnIndex": 0},
                                                  "insertBelow": True, "number": k}})
                    left -= k
            if nr < 2:
                R.append({"deleteTableRow": {"tableObjectId": oid, "cellLocation": {"rowIndex": 1, "columnIndex": 0}}})
            if nc > 2:
                R.append({"insertTableColumns": {"tableObjectId": oid, "cellLocation": {"rowIndex": 0, "columnIndex": 1},
                                                 "insertRight": True, "number": nc - 2}})
            if nc < 2:
                R.append({"deleteTableColumn": {"tableObjectId": oid, "cellLocation": {"rowIndex": 0, "columnIndex": 1}}})
            R.append({"updatePageElementTransform": {"objectId": oid, "applyMode": "ABSOLUTE",
                      "transform": {"scaleX": 1, "scaleY": 1, "translateX": round(x * EMU), "translateY": round(y * EMU), "unit": "EMU"}}})
        else:
            R.append({"createTable": {"objectId": oid, "rows": nr, "columns": nc,
                      "elementProperties": {"pageObjectId": self.sid,
                                            "size": {"width": {"magnitude": round(w * EMU), "unit": "EMU"},
                                                     "height": {"magnitude": round(nr * 20 * EMU), "unit": "EMU"}},
                                            "transform": {"scaleX": 1, "scaleY": 1, "translateX": round(x * EMU),
                                                          "translateY": round(y * EMU), "unit": "EMU"}}}})
            R.append({"updateTableCellProperties": {"objectId": oid, "tableRange": {"location": {"rowIndex": 0, "columnIndex": 0},
                      "rowSpan": 1, "columnSpan": nc},
                      "tableCellProperties": {"tableCellBackgroundFill": {"solidFill": {"color": self._c("table_header_fill")}}},
                      "fields": "tableCellBackgroundFill.solidFill.color"}})
        for k, cw in enumerate(widths):
            R.append({"updateTableColumnProperties": {"objectId": oid, "columnIndices": [k],
                      "tableColumnProperties": {"columnWidth": {"magnitude": round(cw * EMU), "unit": "EMU"}},
                      "fields": "columnWidth"}})
        R.append({"updateTableRowProperties": {"objectId": oid, "rowIndices": list(range(nr)),
                  "tableRowProperties": {"minRowHeight": {"magnitude": 0, "unit": "EMU"}}, "fields": "minRowHeight"}})
        for r, row in enumerate(rows):
            for c in range(nc):
                paras = self.lay.paras(row[c])
                if not plain(paras).strip():
                    continue
                header = r == 0
                colour_name = "table_header_text" if (header and not self.table_base) else None
                if header and self.table_base and self.header_colour:
                    colour_name = self.header_colour       # the model table's own header text colour
                self.page.write_text(oid, paras, size, cell={"rowIndex": r, "columnIndex": c},
                                     bold=None if header and self.table_base else header,
                                     colour_name=colour_name, font=self.p["body_style"].get("font") if not self.table_base else None)

    def _c(self, name):
        from slides_lib import colour
        return colour(self.p["colours"][name])


def has_table(blocks):
    for b in blocks:
        if b["t"] == "table" or (b["t"] == "cols" and any(has_table(c) for c in b["cols"])):
            return True
    return False


def move_target(src_index, target, base, inserted):
    """The insertionIndex to pass to updateSlidesPosition for a copy of the slide at src_index.

    A copy starts straight after its source. Slides measures the target before the moved slide is
    taken out, so a slide moving later in the deck needs one more than the place it should land.
    Slides inserted earlier in this export push a source that sits after the insertion point down."""
    src_now = src_index + (inserted if src_index >= base else 0)
    copy_at = src_now + 1
    return target + 1 if copy_at < target else target


def build_slide(batch, profile, lay, n, cls, title, blocks, index, warnings, inserted=0):
    p = profile
    sid = batch.new_id("sl")
    R = batch.req
    tc, dv = p.get("model_slide") or p.get("table_carrier"), p.get("divider")
    is_div = bool({"divider", "separator", "title", "closing"} & set(cls))
    title_id = None
    sb = SlideBuilder(batch, profile, lay, sid, warnings)
    if is_div and dv:
        mapping = {dv["slide_id"]: sid}
        for e in dv["element_ids"]:
            mapping[e] = batch.new_id("dv")
        R.append({"duplicateObject": {"objectId": dv["slide_id"], "objectIds": mapping}})
        R.append({"updateSlidesPosition": {"slideObjectIds": [sid], "insertionIndex":
                  move_target(dv["index"], index, index - inserted, inserted)}})
        title_id = mapping[dv["title_id"]]
        # a subtitle, if the divider has one, takes the slide's supporting line (.sub, .meta, .kicker, or a paragraph)
        order = {"sub": 0, "meta": 1, "kicker": 2, "lead": 3}
        cands = [b for b in blocks if b["t"] in ("lead", "para") and b.get("text") and b.get("cls") != "num"]
        cands.sort(key=lambda b: order.get(b.get("cls", "lead"), 4))
        sub = cands[0]["text"] if cands else ""
        sub_id = dv.get("subtitle_id")
        for e in dv.get("delete_ids", []):
            if e != sub_id or not sub:
                R.append({"deleteObject": {"objectId": mapping[e]}})
        targets = [(title_id, title)] + ([(mapping[sub_id], sub)] if sub_id and sub else [])
        # Put the new text in at index 0, where it takes the style of the box's first run (the deck's own
        # title style), then delete the old text after it. Clearing the box first would leave only the
        # style of its final newline, which on real decks is often not bold. The space guarantees there
        # is something to delete even if the box was empty. Indexes count UTF-16 code units.
        for oid, text in targets:
            text = plain(rich(inline(text))).replace("\u000b", " ")
            n = len(text.encode("utf-16-le")) // 2
            R.append({"insertText": {"objectId": oid, "text": text, "insertionIndex": 0}})
            R.append({"insertText": {"objectId": oid, "text": " ", "insertionIndex": n}})
            R.append({"deleteText": {"objectId": oid, "textRange": {"type": "FROM_START_INDEX", "startIndex": n}}})
        kind = "title" if "title" in cls else "closing" if "closing" in cls else "divider"
        return sid, title, kind
    statement = "statement" in cls
    if tc:
        # every content slide is a copy of the deck's own model slide, so it keeps the deck's
        # footer, slide number, and decoration; the copy's own content is deleted
        mapping = {tc["slide_id"]: sid}
        for e in tc["element_ids"]:
            mapping[e] = batch.new_id("cr")
        R.append({"duplicateObject": {"objectId": tc["slide_id"], "objectIds": mapping}})
        R.append({"updateSlidesPosition": {"slideObjectIds": [sid], "insertionIndex":
                  move_target(tc["index"], index, index - inserted, inserted)}})
        use_table = has_table(blocks) and tc.get("table_id")
        keep = set(tc.get("keep_ids", []))
        if use_table:
            keep.add(tc["table_id"])
        if tc.get("title_id") and not statement:
            keep.add(tc["title_id"])
            title_id = mapping[tc["title_id"]]
            R.append({"insertText": {"objectId": title_id, "text": " ", "insertionIndex": 0}})
            R.append({"deleteText": {"objectId": title_id, "textRange": {"type": "ALL"}}})
        for e in tc["element_ids"]:
            if e not in keep:
                R.append({"deleteObject": {"objectId": mapping[e]}})
    if tc and use_table:
        base = mapping[tc["table_id"]]
        rows, cols = tc.get("rows", 2), tc.get("columns", 2)
        for r in range(rows - 1, 1, -1):
            R.append({"deleteTableRow": {"tableObjectId": base, "cellLocation": {"rowIndex": r, "columnIndex": 0}}})
        for c in range(cols - 1, 1, -1):
            R.append({"deleteTableColumn": {"tableObjectId": base, "cellLocation": {"rowIndex": 0, "columnIndex": c}}})
        for r in range(2):
            for c in range(2):
                loc = {"rowIndex": r, "columnIndex": c}
                R.append({"insertText": {"objectId": base, "cellLocation": loc, "text": " ", "insertionIndex": 0}})
                R.append({"deleteText": {"objectId": base, "cellLocation": loc, "textRange": {"type": "ALL"}}})
        sb.table_base = base
        sb.header_colour = tc.get("header_text_colour")
    elif not tc:
        if has_table(blocks):
            warnings.append(f"slide {n}: no model_slide with a table in the profile, so the table uses "
                            "Slides' default padding and colours")
        maps = []
        for ph in p.get("content_layout_placeholders", []):
            maps.append({"layoutPlaceholder": {"type": ph["type"], "index": ph.get("index", 0)},
                         "objectId": batch.new_id("ph")})
        req = {"createSlide": {"objectId": sid, "insertionIndex": index,
                               "slideLayoutReference": {"layoutId": p.get("content_layout_id", "")}}}
        if maps:
            req["createSlide"]["placeholderIdMappings"] = maps
        R.append(req)
        for ph, mp in zip(p.get("content_layout_placeholders", []), maps):
            if ph.get("use") == "title":
                title_id = mp["objectId"]
            else:
                R.append({"deleteObject": {"objectId": mp["objectId"]}})
    ts = p["title_style"]
    tx, ty, tw, th = (v / EMU for v in p["title_box_emu"])
    ttext = rich(inline(title).replace("\u000b", " "))
    for q in ttext:
        q["runs"] = [(t, False) for t, _ in q["runs"]]
    x, y, w, h = (v / EMU for v in p["content_box_emu"])
    x, w = x + PAD_X, w - 2 * PAD_X          # line text up with the title's text, inside its padding
    if statement:
        body = " ".join(inline(b.get("text", "")) for b in blocks if b.get("text"))
        paras = rich(inline(title)) + (rich(body) if body else [])
        sb.page.text_box(x + w * 0.08, ty, w * 0.84, y + h - ty, paras, round(ts["size_pt"] * 1.4, 1),
                         align="CENTER", valign="MIDDLE", colour_name=ts.get("colour", "text"),
                         bold=ts.get("bold", False), font=ts.get("font"), para_gap=ts["size_pt"] * 0.6)
        return sid, title, "statement"
    if title_id:
        sb.page.write_text(title_id, ttext, ts["size_pt"], colour_name=ts.get("colour"), bold=ts.get("bold"),
                           font=ts.get("font"))
    else:
        sb.page.text_box(tx + PAD_X, ty, tw - 2 * PAD_X, th, ttext, ts["size_pt"], valign="MIDDLE",
                         colour_name=ts.get("colour", "text"), bold=ts.get("bold", False), font=ts.get("font"))
    if est_lines(ttext, tw - 2 * PAD_X, ts["size_pt"], profile["char_width_em"]) > 1:
        warnings.append(f"slide {n}: the title wraps onto a second line at {ts['size_pt']}pt. Leave it as it is "
                        "(titles keep one size, and a wrapped title is the user's call), and mention it to the "
                        "user with a shorter wording they could choose")
    scale = 1.0
    while True:
        need = sum(lay.h(b, w, scale) for b in blocks) + GAP * max(0, len(blocks) - 1)
        figs = sum(1 for b in blocks if b["t"] == "fig")
        if need + figs * 60 <= h or scale <= 0.6:
            break
        scale = round(scale - 0.03, 3)
    if need + figs * 60 > h:
        warnings.append(f"slide {n}: content needs about {need + figs * 60:.0f}pt but {h:.0f}pt is free, "
                        "even at the minimum sizes; split the slide or cut text")
    if scale < 1:
        warnings.append(f"slide {n}: text reduced to {scale:.0%} of the body size to fit")
    sb.emit(blocks, x, y, w, h, scale)
    if sb.table_base:
        R.append({"deleteObject": {"objectId": sb.table_base}})
    return sid, title, "content"


def parse_range(spec, n):
    if not spec:
        return list(range(1, n + 1))
    out = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("--profile", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--slides", help="Marp slide numbers to export, such as 2-9,12 (default: all)")
    ap.add_argument("--include-title", action="store_true", help="also export the title slide")
    ap.add_argument("--include-closing", action="store_true", help="also export the closing slide")
    ap.add_argument("--list-page-refs", action="store_true",
                    help="print every 'page N' reference, numbered, with its context, and write nothing")
    ap.add_argument("--page-refs", help="reference numbers from --list-page-refs that point at this deck, such as 1,3, "
                                        "or 'all'; each is renumbered to where its slide lands in the Google deck")
    a = ap.parse_args(argv)
    try:
        profile = load_profile(a.profile)
    except ProfileError as e:
        print(e, file=sys.stderr)
        return 2
    with open(a.deck) as f:
        md = f.read()
    slides = split_slides(md)
    refs = page_refs(slides)
    if a.list_page_refs:
        for r in refs:
            print(f"{r['n']}: slide {r['slide']}: {r['ref']!r} in \"...{r['context']}...\"")
        if not refs:
            print("no page references")
        return 0
    wanted = parse_range(a.slides, len(slides))
    for n in wanted:
        if n < 1 or n > len(slides):
            print(f"slide {n} does not exist (the deck has {len(slides)})", file=sys.stderr)
            return 2

    def skipped(n):
        cls = slide_class(slides[n - 1])
        return ("title" in cls and not a.include_title) or ("closing" in cls and not a.include_closing)
    exported = [n for n in wanted if not skipped(n)]
    landing = {n: profile["insert_index"] + 2 + i for i, n in enumerate(exported)}   # 1-based Google positions
    if a.page_refs:
        chosen = set(range(1, len(refs) + 1)) if a.page_refs == "all" else set(parse_range(a.page_refs, len(refs)))
        bad = sorted(k for k in chosen if not 1 <= k <= len(refs))
        if bad:
            print(f"--page-refs names {bad}, but the deck has {len(refs)} page references "
                  "(see --list-page-refs)", file=sys.stderr)
            return 2
        missing = [(r["n"], p) for r in refs if r["n"] in chosen for p in ref_numbers(r["ref"]) if p not in landing]
        if missing:
            print("these references point at slides this export does not include, so they cannot be renumbered: "
                  + ", ".join(f"reference {k} (page {p})" for k, p in missing)
                  + ". Export those slides too, or leave the references out of --page-refs", file=sys.stderr)
            return 2
        slides = shift_page_refs(slides, lambda p: landing[p], chosen)
    lay = Layout(profile, os.path.dirname(os.path.abspath(a.deck)))
    batch = Batch(profile["id_prefix"])
    index = profile["insert_index"] + 1
    manifest = {"presentation_id": profile["presentation_id"], "insert_after_slide_id": profile["insert_after_slide_id"],
                "slides": [], "skipped": []}
    for n in wanted:
        cls, title, blocks = parse_slide(slides[n - 1])
        if ("title" in cls and not a.include_title) or ("closing" in cls and not a.include_closing):
            manifest["skipped"].append({"marp_slide": n, "why": f"{' '.join(cls)} slide"})
            continue
        warnings = dropped_formatting(slides[n - 1])
        sid, title, kind = build_slide(batch, profile, lay, n, cls, title, blocks, index, warnings,
                                       inserted=len(manifest["slides"]))
        manifest["slides"].append({"marp_slide": n, "slide_id": sid, "position": index + 1, "kind": kind,
                                   "title": plain(rich(inline(title))), "warnings": warnings})
        index += 1
    if refs and not a.page_refs:
        manifest["note"] = (f"the deck has {len(refs)} 'page N' references, left as they are; run --list-page-refs "
                            "and ask the user which point at this deck, then pass those to --page-refs")
    os.makedirs(a.out, exist_ok=True)
    for old in os.listdir(a.out):
        if re.fullmatch(r"batch-\d+\.json", old):
            os.remove(os.path.join(a.out, old))
    chunks = split_batches(batch.req, profile["max_requests_per_batch"])
    for i, ch in enumerate(chunks, 1):
        with open(os.path.join(a.out, f"batch-{i:02d}.json"), "w") as f:
            json.dump(ch, f)
    manifest["batches"] = [{"file": f"batch-{i:02d}.json", "requests": len(ch)} for i, ch in enumerate(chunks, 1)]
    manifest["created_ids"] = batch.created
    manifest["text_kinds"] = batch.text_kinds
    manifest["geometry"] = created_geometry(batch.req)
    with open(os.path.join(a.out, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print(f"{len(manifest['slides'])} slides, {len(batch.req)} requests in {len(chunks)} batches -> {a.out}")
    for s in manifest["slides"]:
        for w in s["warnings"]:
            print(f"  WARN slide {s['marp_slide']}: {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

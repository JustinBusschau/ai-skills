"""Shared helpers for building Google Slides API batchUpdate requests.

Nothing here calls the API. Scripts write request lists as JSON, and Claude sends
them through the Google Slides connector. Units are points unless a name says EMU.
"""
import json
import re

EMU = 12700                 # EMU per point
PAD_X, PAD_Y = 7.2, 3.6     # fixed text padding inside shapes made through the API
LINE_H = 1.2                # line height as a multiple of the font size
ID_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_\-:]{4,49}$")
CONNECTABLE = {"RECTANGLE", "ROUND_RECTANGLE", "DIAMOND"}   # connection sites 0 top, 1 left, 2 bottom, 3 right

DEFAULT_COLOURS = {
    "text": "DARK1", "line": "DARK1", "outline": "DARK2",
    "box": "LIGHT1", "zone": "LIGHT2", "ext": "LIGHT2", "data": "ACCENT2",
    "note_fill": "LIGHT2", "fig_fill": "LIGHT2", "label_fill": "LIGHT1",
    "table_header_fill": "ACCENT1", "table_header_text": "LIGHT1",
}


class ProfileError(ValueError):
    pass


# ------------------------------------------------------------------ profile
def load_profile(path):
    with open(path) as f:
        p = json.load(f)
    problems = check_profile(p)
    if problems:
        raise ProfileError("profile problems:\n  " + "\n  ".join(problems))
    p.setdefault("colours", {})
    for k, v in DEFAULT_COLOURS.items():
        p["colours"].setdefault(k, v)
    p.setdefault("char_width_em", 0.55)
    p.setdefault("min_size_pt", {})
    p["min_size_pt"].setdefault("body", 9)
    p["min_size_pt"].setdefault("table", 8)
    p["min_size_pt"].setdefault("diagram", 7)
    p.setdefault("round_corners", True)
    p.setdefault("max_requests_per_batch", 200)
    return p


def check_profile(p):
    """Return a list of problems with a deck profile (empty when it is usable)."""
    out = []
    need = ["presentation_id", "page_size_emu", "title_box_emu",
            "title_style", "content_box_emu", "body_style", "id_prefix", "insert_after_slide_id", "insert_index"]
    for k in need:
        if k not in p:
            out.append(f"missing {k}")
    if "insert_index" in p and (not isinstance(p["insert_index"], int) or isinstance(p["insert_index"], bool)
                                or p["insert_index"] < 0):
        out.append("insert_index must be a whole number, zero or more (the slide's zero-based position)")
    if not p.get("model_slide") and not p.get("table_carrier") and not p.get("content_layout_id"):
        out.append("needs a model_slide, or a content_layout_id for new slides")
    if out:
        return out
    pw, ph = p["page_size_emu"]
    for name in ("title_box_emu", "content_box_emu"):
        x, y, w, h = p[name]
        if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > pw + 1 or y + h > ph + 1:
            out.append(f"{name} {p[name]} is empty or outside the page {pw}x{ph}")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{1,7}", p["id_prefix"]):
        out.append("id_prefix must be 2 to 8 letters or digits, starting with a letter")
    for name in ("title_style", "body_style"):
        st = p[name]
        if not isinstance(st.get("size_pt"), (int, float)) or st["size_pt"] <= 0:
            out.append(f"{name}.size_pt must be a positive number")
    for k, v in p.get("colours", {}).items():
        if not is_colour(v):
            out.append(f"colours.{k} = {v!r} is not a theme colour name or #RRGGBB")
    for key in ("model_slide", "table_carrier"):
        tc = p.get(key)
        if tc and not all(k in tc for k in ("slide_id", "element_ids", "index")):
            out.append(f"{key} needs slide_id, element_ids, and index (its zero-based position in the deck)")
        if tc and tc.get("table_id") and tc["table_id"] not in tc["element_ids"]:
            out.append(f"{key}.table_id must be one of its element_ids")
        if tc and tc.get("title_id") and tc["title_id"] not in tc["element_ids"]:
            out.append(f"{key}.title_id must be one of its element_ids")
    dv = p.get("divider")
    if dv and not all(k in dv for k in ("slide_id", "title_id", "element_ids", "index")):
        out.append("divider needs slide_id, title_id, element_ids, and index (its zero-based position)")
    return out


THEME = {"DARK1", "LIGHT1", "DARK2", "LIGHT2", "ACCENT1", "ACCENT2", "ACCENT3", "ACCENT4",
         "ACCENT5", "ACCENT6", "HYPERLINK", "FOLLOWED_HYPERLINK", "TEXT1", "BACKGROUND1",
         "TEXT2", "BACKGROUND2"}


def is_colour(v):
    return v in THEME or bool(re.fullmatch(r"#[0-9A-Fa-f]{6}", str(v)))


def colour(v):
    if v in THEME:
        return {"themeColor": v}
    v = v.lstrip("#")
    return {"rgbColor": {"red": int(v[0:2], 16) / 255, "green": int(v[2:4], 16) / 255,
                         "blue": int(v[4:6], 16) / 255}}


# ------------------------------------------------------------------ text model
def rich(text):
    """Turn 'plain **bold** text' (with \\n paragraph breaks) into paragraphs of runs."""
    paras = []
    for line in text.split("\n"):
        runs = []
        for part in re.split(r"(\*\*.+?\*\*)", line):
            if not part:
                continue
            if part.startswith("**") and part.endswith("**") and len(part) > 4:
                runs.append((part[2:-2], True))
            else:
                runs.append((part, False))
        paras.append({"runs": runs or [("", False)], "level": 0})
    return paras


def plain(paras):
    return "\n".join("".join(t for t, _ in p["runs"]) for p in paras)


def est_lines(paras, inner_w, size, char_w):
    per = max(4, int(inner_w / (char_w * size)))
    n = 0
    for p in paras:
        txt = "".join(t for t, _ in p["runs"])
        for seg in txt.split("\u000b"):
            words, cur, lines = seg.split(), 0, 1
            for w in words:
                L = len(w) + (1 if cur else 0)
                if cur and cur + L > per:
                    lines += 1
                    cur = len(w)
                else:
                    cur += L
                while cur > per:          # a word longer than the line wraps mid-word
                    lines += 1
                    cur -= per
            n += lines
    return n


def longest_word(paras):
    return max([len(w) for p in paras for t, _ in p["runs"] for w in t.split()] or [0])


def est_height(paras, inner_w, size, char_w, para_gap=0.0):
    return est_lines(paras, inner_w, size, char_w) * size * LINE_H + para_gap * max(0, len(paras) - 1)


# ------------------------------------------------------------------ requests
class Batch:
    """Collects requests and the object IDs this export creates."""

    def __init__(self, prefix):
        self.prefix, self.req, self.n, self.created = prefix, [], 0, []
        self.text_kinds = {}          # object ID -> "body", "table", or "diagram", for the font-size check

    def new_id(self, tag):
        self.n += 1
        oid = f"{self.prefix}_{tag}{self.n}"
        assert ID_RE.match(oid), oid
        self.created.append(oid)
        return oid


class Page:
    def __init__(self, batch, page_id, profile):
        self.b, self.page, self.p = batch, page_id, profile
        self.c = profile["colours"]
        self.cw = profile["char_width_em"]
        self.font = profile["body_style"].get("font")
        self.warnings = []
        self.kind = "body"            # render_diagram switches this to "diagram" while it draws

    @property
    def req(self):
        return self.b.req

    def props(self, x, y, w, h):
        return {"pageObjectId": self.page,
                "size": {"width": {"magnitude": max(1, round(w * EMU)), "unit": "EMU"},
                         "height": {"magnitude": max(1, round(h * EMU)), "unit": "EMU"}},
                "transform": {"scaleX": 1, "scaleY": 1, "translateX": round(x * EMU),
                              "translateY": round(y * EMU), "unit": "EMU"}}

    # ---- text
    def write_text(self, oid, paras, size, align="START", colour_name=None, bold=None, font=None,
                   bullets=False, cell=None, line_spacing=100, para_gap=0, kind=None):
        """kind: the minimum-size class of this text ("body", "table", or "diagram"); small text in a
        t-sm, t-xs, or t-md block uses the table minimum, so the converter passes "table" for it."""
        text = ""
        bold_ranges, bullet_ranges = [], []
        for i, p in enumerate(paras):
            start = len(text)
            if p.get("level", 0) and bullets:
                text += "\t" * p["level"]
            for t, b in p["runs"]:
                s = len(text)
                text += t
                if b:
                    bold_ranges.append((s, len(text)))
            if i < len(paras) - 1:
                text += "\n"
            bullet_ranges.append((start, len(text)))
        if not text.strip():
            return
        loc = {"cellLocation": cell} if cell else {}
        self.b.text_kinds[oid] = "table" if cell else (kind or self.kind)
        self.req.append({"insertText": {"objectId": oid, **loc, "text": text}})
        style = {"fontSize": {"magnitude": round(size, 2), "unit": "PT"}}
        fields = ["fontSize"]
        if font or (font is None and self.font and cell is None):
            style["fontFamily"] = font or self.font
            fields.append("fontFamily")
        if colour_name:
            style["foregroundColor"] = {"opaqueColor": colour(self.c.get(colour_name, colour_name))}
            fields.append("foregroundColor")
        if bold is not None:
            style["bold"] = bold
            fields.append("bold")
        self.req.append({"updateTextStyle": {"objectId": oid, **loc, "textRange": {"type": "ALL"},
                                             "style": style, "fields": ",".join(fields)}})
        if cell is None:
            self.req.append({"updateParagraphStyle": {"objectId": oid, "textRange": {"type": "ALL"},
                "style": {"alignment": align, "lineSpacing": line_spacing,
                          "spaceAbove": {"magnitude": 0, "unit": "PT"},
                          "spaceBelow": {"magnitude": para_gap, "unit": "PT"}},
                "fields": "alignment,lineSpacing,spaceAbove,spaceBelow"}})
        for s, e in bold_ranges:
            if e > s:
                self.req.append({"updateTextStyle": {"objectId": oid, **loc,
                    "textRange": {"type": "FIXED_RANGE", "startIndex": s, "endIndex": e},
                    "style": {"bold": True}, "fields": "bold"}})
        if bullets:
            self.req.append({"createParagraphBullets": {"objectId": oid, "textRange": {"type": "ALL"},
                                                        "bulletPreset": "BULLET_DISC_CIRCLE_SQUARE"}})

    def text_box(self, x, y, w, h, paras, size, **kw):
        """A free text box. (x, y, w, h) is the area the text should occupy; padding is added outside it."""
        oid = self.b.new_id("tx")
        self.req.append({"createShape": {"objectId": oid, "shapeType": "TEXT_BOX",
                         "elementProperties": self.props(x - PAD_X, y - PAD_Y, w + 2 * PAD_X, h + 2 * PAD_Y)}})
        valign = kw.pop("valign", "TOP")
        fill = kw.pop("fill", None)
        sp, fields = {"contentAlignment": valign}, ["contentAlignment"]
        if fill:
            sp["shapeBackgroundFill"] = {"solidFill": {"color": colour(self.c.get(fill, fill))}}
            fields.append("shapeBackgroundFill.solidFill.color")
        self.req.append({"updateShapeProperties": {"objectId": oid, "shapeProperties": sp, "fields": ",".join(fields)}})
        self.write_text(oid, paras, size, **kw)
        return oid

    def shape(self, kind, x, y, w, h, fill="box", outline="outline", weight=0.75, dash="SOLID",
              paras=None, size=None, align="CENTER", valign="MIDDLE", min_size=None):
        """A filled shape with optional centred text. Text that cannot fit inside the fixed padding
        goes in a padding-free text box over the shape, grouped with it. Returns the shape ID and
        the ID to use when grouping (the pair's group, or the shape itself)."""
        oid = self.b.new_id("sh")
        self.req.append({"createShape": {"objectId": oid, "shapeType": kind,
                                         "elementProperties": self.props(x, y, w, h)}})
        sp, fields = {"contentAlignment": valign}, ["contentAlignment"]
        if fill:
            sp["shapeBackgroundFill"] = {"solidFill": {"color": colour(self.c.get(fill, fill))}}
            fields.append("shapeBackgroundFill.solidFill.color")
        else:
            sp["shapeBackgroundFill"] = {"propertyState": "NOT_RENDERED"}
            fields.append("shapeBackgroundFill.propertyState")
        if outline:
            sp["outline"] = {"outlineFill": {"solidFill": {"color": colour(self.c.get(outline, outline))}},
                             "weight": {"magnitude": weight, "unit": "PT"}, "dashStyle": dash}
            fields += ["outline.outlineFill.solidFill.color", "outline.weight", "outline.dashStyle"]
        else:
            sp["outline"] = {"propertyState": "NOT_RENDERED"}
            fields.append("outline.propertyState")
        self.req.append({"updateShapeProperties": {"objectId": oid, "shapeProperties": sp, "fields": ",".join(fields)}})
        top = oid
        if paras and plain(paras).strip():
            inset = 0.82 if kind == "DIAMOND" else 1.0      # a diamond's usable width is narrower
            if self.fits(paras, w * inset - 2 * PAD_X, h - 2, size):
                self.write_text(oid, paras, size, align=align, colour_name="text")
            else:
                s = size
                floor = min_size or size
                while s > floor and not self.fits(paras, w - 3, h - 1, s):
                    s = round(s - 0.25, 2)
                if not self.fits(paras, w - 3, h - 1, s):
                    self.warnings.append(f"text may overflow its box at {s}pt: {plain(paras)[:50]!r}")
                ow = w - 3            # an overlay label may use the full width, even across a diamond's middle
                tid = self.text_box(x + 1.5, y + 0.5, ow, h - 1, paras, s, align=align,
                                    valign=valign, colour_name="text")
                top = self.group([oid, tid])
        return oid, top

    def fits(self, paras, inner_w, inner_h, size):
        inner_w = inner_w / 1.08            # bold runs and capitals are wider than the average
        if inner_w <= 0 or longest_word(paras) * self.cw * size > inner_w:
            return False
        return est_height(paras, inner_w, size, self.cw) <= inner_h

    def line(self, x1, y1, x2, y2, start_arrow=False, end_arrow=False, dash="SOLID",
             colour_name="line", weight=0.75, category="STRAIGHT", start=None, end=None):
        """A line from (x1, y1) to (x2, y2). Horizontal and vertical lines are drawn exactly.
        start/end = (objectId, site) attach the ends to shapes, and Slides then routes the line itself."""
        if (x2 < x1) or (x1 == x2 and y2 < y1):
            x1, y1, x2, y2 = x2, y2, x1, y1
            start_arrow, end_arrow = end_arrow, start_arrow
            start, end = end, start
        if not (start and end) and x1 != x2 and y1 != y2:
            raise ValueError("unattached lines must be horizontal or vertical")
        oid = self.b.new_id("ln")
        ey = min(y1, y2)
        self.req.append({"createLine": {"objectId": oid, "lineCategory": category,
                         "elementProperties": self.props(x1, ey, max(x2 - x1, 0.01), max(abs(y2 - y1), 0.01))}})
        lp = {"lineFill": {"solidFill": {"color": colour(self.c.get(colour_name, colour_name))}},
              "weight": {"magnitude": weight, "unit": "PT"}, "dashStyle": dash,
              "startArrow": "FILL_ARROW" if start_arrow else "NONE",
              "endArrow": "FILL_ARROW" if end_arrow else "NONE"}
        f = ["lineFill.solidFill.color", "weight", "dashStyle", "startArrow", "endArrow"]
        if start:
            lp["startConnection"] = {"connectedObjectId": start[0], "connectionSiteIndex": start[1]}
            f.append("startConnection")
        if end:
            lp["endConnection"] = {"connectedObjectId": end[0], "connectionSiteIndex": end[1]}
            f.append("endConnection")
        self.req.append({"updateLineProperties": {"objectId": oid, "lineProperties": lp, "fields": ",".join(f)}})
        return oid

    def group(self, ids):
        gid = self.b.new_id("gp")
        self.req.append({"groupObjects": {"groupObjectId": gid, "childrenObjectIds": list(ids)}})
        return gid


# ------------------------------------------------------------------ diagrams
def render_diagram(page, prims, natural_w, natural_h, x, y, w, h):
    """Draw neutral diagram primitives scaled into the box (x, y, w, h). Returns the group ID."""
    p = page.p
    s = min(w / natural_w, h / natural_h)
    biggest = max([q.get("size", 10) for q in prims] or [10])
    s = min(s, p["body_style"]["size_pt"] / biggest)     # diagram text never larger than body text
    ox = x + (w - natural_w * s) / 2
    oy = y
    floor = p["min_size_pt"]["diagram"]
    tops, node_ids, node_kind, node_geom = [], {}, {}, {}
    floored = False
    kind_before, page.kind = page.kind, "diagram"

    def X(v):
        return ox + v * s

    def Y(v):
        return oy + v * s

    def size(v):
        nonlocal floored
        if v * s < floor:
            floored = True
        return max(floor, round(v * s, 2))

    order = sorted(prims, key=lambda q: {"zone": 0, "box": 1, "line": 2, "edge": 3, "label": 4}[q["k"]])
    for q in order:
        if q["k"] in ("zone", "box"):
            kind = q.get("shape", "RECTANGLE")
            if kind == "RECTANGLE" and p.get("round_corners") and q["k"] == "box":
                kind = "ROUND_RECTANGLE"
            oid, top = page.shape(kind, X(q["x"]), Y(q["y"]), q["w"] * s, q["h"] * s,
                                  fill=q.get("role", "box"), outline=q.get("outline", "outline"),
                                  weight=q.get("weight", 0.75), dash=q.get("dash", "SOLID"),
                                  paras=q.get("text") if q["k"] == "box" else None,
                                  size=size(q.get("size", 10)), align=q.get("align", "CENTER"),
                                  valign=q.get("valign", "MIDDLE"), min_size=floor)
            tops.append(top)
            if q.get("id"):
                node_ids[q["id"]], node_kind[q["id"]] = oid, kind
                node_geom[q["id"]] = (q["x"], q["y"], q["w"], q["h"])
            if q["k"] == "zone" and q.get("text"):
                tops.append(page.text_box(X(q["x"] + 6), Y(q["y"] + 4), q["w"] * s - 12 * s,
                                          size(q.get("size", 10)) * LINE_H, q["text"], size(q.get("size", 10)),
                                          bold=True, colour_name="text"))
        elif q["k"] == "line":
            (x1, y1), (x2, y2) = q["pts"][0], q["pts"][-1]
            tops.append(page.line(X(x1), Y(y1), X(x2), Y(y2), start_arrow=q.get("start_arrow", False),
                                  end_arrow=q.get("end_arrow", False), dash=q.get("dash", "SOLID"),
                                  weight=q.get("weight", 0.75)))
        elif q["k"] == "edge":
            tops += draw_edge(page, q, node_ids, node_kind, node_geom, X, Y)
        elif q["k"] == "label":
            tops.append(page.text_box(X(q["x"]), Y(q["y"]), q["w"] * s, q["h"] * s, q["text"],
                                      size(q.get("size", 10)), align=q.get("align", "CENTER"),
                                      valign=q.get("valign", "MIDDLE"), bold=q.get("bold"),
                                      colour_name="text", fill=q.get("fill")))
    page.kind = kind_before
    if floored:
        page.warnings.append(f"diagram text raised to the {floor}pt minimum, so labels may crowd; "
                             "consider a wider area for the diagram")
    return page.group(tops) if len(tops) > 1 else tops[0]


def sites(a, b):
    """Connection sites for an edge from box a to box b: (x, y, w, h) in diagram units."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    dx = (bx + bw / 2) - (ax + aw / 2)
    dy = (by + bh / 2) - (ay + ah / 2)
    if by >= ay + ah - 1:
        return 2, 0          # below: bottom to top
    if by + bh <= ay + 1:
        return 0, 2          # above
    return (3, 1) if dx >= 0 else (1, 3)


def draw_edge(page, q, node_ids, node_kind, node_geom, X, Y):
    out = []
    src, tgt = q["src"], q["tgt"]
    a, b = node_geom[src], node_geom[tgt]
    sa, sb = sites(a, b)
    pt = {0: lambda g: (g[0] + g[2] / 2, g[1]), 1: lambda g: (g[0], g[1] + g[3] / 2),
          2: lambda g: (g[0] + g[2] / 2, g[1] + g[3]), 3: lambda g: (g[0] + g[2], g[1] + g[3] / 2)}
    (x1, y1), (x2, y2) = pt[sa](a), pt[sb](b)
    aligned = abs(x1 - x2) < 0.5 or abs(y1 - y2) < 0.5
    kw = dict(start_arrow=q.get("start_arrow", False), end_arrow=q.get("end_arrow", True),
              dash=q.get("dash", "SOLID"))
    if node_kind[src] in CONNECTABLE and node_kind[tgt] in CONNECTABLE:
        if aligned:
            x2 = x1 if abs(x1 - x2) < 0.5 else x2
            y2 = y1 if abs(y1 - y2) < 0.5 else y2
        out.append(page.line(X(x1), Y(y1), X(x2), Y(y2), category="STRAIGHT" if aligned else "BENT",
                             start=(node_ids[src], sa), end=(node_ids[tgt], sb), **kw))
    elif aligned:
        out.append(page.line(X(x1), Y(y1), X(x2), Y(y1 if abs(y1 - y2) < 0.5 else y2), **kw))
    else:                    # an elbow made of two straight segments
        mid = (x2, y1) if sa in (1, 3) else (x1, y2)
        out.append(page.line(X(x1), Y(y1), X(mid[0]), Y(mid[1]), dash=kw["dash"], start_arrow=kw["start_arrow"]))
        out.append(page.line(X(mid[0]), Y(mid[1]), X(x2), Y(y2), dash=kw["dash"], end_arrow=kw["end_arrow"]))
    if q.get("label"):
        lx, ly = q.get("label_xy") or ((x1 + x2) / 2, (y1 + y2) / 2)
        lw = max(len(plain(q["label"])) * page.cw * q.get("size", 10) + 4, 12)
        out.append(page.text_box(X(lx - lw / 2), Y(ly - q.get("size", 10) * 0.7), lw * (X(1) - X(0)),
                                 q.get("size", 10) * 1.4 * (X(1) - X(0)), q["label"],
                                 max(page.p["min_size_pt"]["diagram"], q.get("size", 10) * (X(1) - X(0))),
                                 align="CENTER", valign="MIDDLE", colour_name="text", fill="label_fill"))
    return out


def split_batches(requests, limit):
    """Split a request list into ordered chunks of at most `limit` requests. A chunk ends before the
    last create request that fits, so a shape and the requests that style it stay together, unless
    no create request falls in the second half of the chunk (a large table's cells, for example),
    in which case it ends at the limit."""
    out, cur = [], []
    creates = ("createShape", "createLine", "createSlide", "duplicateObject", "createTable")
    for r in requests:
        if len(cur) >= limit:
            cut = max((i for i, q in enumerate(cur) if next(iter(q)) in creates), default=0)
            if cut < limit // 2:
                cut = len(cur)
            out.append(cur[:cut])
            cur = cur[cut:]
        cur.append(r)
    if cur:
        out.append(cur)
    return out


def created_geometry(requests):
    """Object ID -> [x, y, base width, base height, scaleX, scaleY] in EMU for every shape, line,
    and table the requests create, so the checker can tell where a later move puts them."""
    out = {}
    for r in requests:
        (name, body), = r.items()
        if name in ("createShape", "createLine", "createTable"):
            ep = body["elementProperties"]
            t, sz = ep.get("transform", {}), ep.get("size", {})
            out[body["objectId"]] = [t.get("translateX", 0), t.get("translateY", 0),
                                     sz.get("width", {}).get("magnitude", 0), sz.get("height", {}).get("magnitude", 0),
                                     t.get("scaleX", 1), t.get("scaleY", 1)]
    return out

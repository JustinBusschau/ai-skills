"""Convert diagrams into neutral primitives that slides_lib.render_diagram draws natively.

Three sources are supported:
  - Mermaid flowcharts: node and edge geometry from the SVG that render.sh produced,
    node shapes and classes from the .mmd source.
  - Mermaid sequence diagrams: laid out here from the .mmd source.
  - SVGs written by the print-diagram skill (data-generator="print-diagram").
Anything else raises Unsupported, and the caller inserts a placeholder.

Each converter returns (primitives, natural_width, natural_height, notes).
"""
import base64
import html
import json
import re

from slides_lib import rich


class Unsupported(Exception):
    pass


def kind_of(mmd_text):
    for line in mmd_text.splitlines():
        s = line.strip()
        if not s or s.startswith("%%"):
            continue
        first = s.split()[0]
        if first in ("flowchart", "graph"):
            return "flowchart"
        if first == "sequenceDiagram":
            return "sequence"
        return first
    return "empty"


# ------------------------------------------------------------------ label text
def label_paras(fragment):
    """Mermaid label HTML to paragraphs. A <br> straight after a bold heading starts a new
    paragraph; other <br> breaks were only there to narrow Mermaid's box, so they become spaces."""
    t = fragment
    t = re.sub(r"</?(p|span|div)[^>]*>", "", t)
    t = re.sub(r"(</b>)\s*<br\s*/?>", r"\1\n", t)
    t = re.sub(r"<br\s*/?>", " ", t)
    t = re.sub(r"<b>(.*?)</b>", r"**\1**", t, flags=re.S)
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t)
    t = re.sub(r"[ \t]+", " ", t).strip()
    t = "\n".join(x.strip() for x in t.split("\n"))
    return rich(t)


# ------------------------------------------------------------------ flowchart
SHAPES = [  # (opening, closing, Slides shape); longest openings first
    ("[(", ")]", "CAN"), ("((", "))", "ELLIPSE"), ("([", "])", "ROUND_RECTANGLE"),
    ("[[", "]]", "RECTANGLE"), ("{{", "}}", "HEXAGON"), ("[/", "/]", "PARALLELOGRAM"),
    ("{", "}", "DIAMOND"), ("(", ")", "ROUND_RECTANGLE"), ("[", "]", "RECTANGLE"), (">", "]", "RECTANGLE"),
]
ROLE_OF_CLASS = {"entry": "entry", "core": "core", "ext": "ext", "decision": "decision",
                 "output": "output", "zone": "zone", "zone2": "zone", "zone3": "zone"}


def mmd_nodes(mmd):
    """Node id -> Slides shape, read from the Mermaid source."""
    shapes = {}
    for m in re.finditer(r"([A-Za-z0-9_\-]+)\s*(\[\(|\(\(|\(\[|\[\[|\{\{|\[/|\{|\(|\[|>)", mmd):
        nid, op = m.group(1), m.group(2)
        if nid in ("subgraph", "end", "class", "classDef", "style", "linkStyle", "flowchart", "graph"):
            continue
        shape = next(s for o, c, s in SHAPES if o == op)
        shapes.setdefault(nid, shape)
    return shapes


def _num(s):
    return float(s)


def flowchart(mmd, svg):
    shapes = mmd_nodes(mmd)
    vb = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', svg)
    if not vb:
        raise Unsupported("the SVG has no viewBox")
    vx, vy, W, H = map(_num, vb.groups())
    prims, notes, geom = [], [], {}

    for m in re.finditer(r'<g class="cluster[^"]*" id="[^"]*?-?([A-Za-z0-9_]+)"[^>]*>\s*<rect[^>]*?x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="([\d.]+)"', svg):
        cid, x, y, w, h = m.group(1), *map(_num, m.groups()[1:])
        after = svg[m.end():m.end() + 1500]
        lab = re.search(r'<span class="nodeLabel"[^>]*>(.*?)</span>', after, re.S)
        prims.append({"k": "zone", "id": "z_" + cid, "x": x - vx, "y": y - vy, "w": w, "h": h, "role": "zone",
                      "text": label_paras(lab.group(1)) if lab else None, "size": 10})

    node_re = re.compile(r'<g class="node ([^"]*)" id="[^"]*?flowchart-(.+?)-\d+"[^>]*transform="translate\(([-\d.]+),\s*([-\d.]+)\)">')
    for m in node_re.finditer(svg):
        classes, nid, tx, ty = m.group(1).split(), m.group(2), _num(m.group(3)), _num(m.group(4))
        body = svg[m.end():m.end() + 60000]
        end = body.find('<g class="node ')
        body = body[:end] if end > 0 else body
        bbox = None
        r = re.match(r'\s*<rect[^>]*?x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="([\d.]+)"', body)
        if r:
            bbox = tuple(map(_num, r.groups()))
        poly = re.match(r'\s*<polygon points="([^"]+)"[^>]*?(?:transform="translate\(([-\d.]+),\s*([-\d.]+)\)")?', body)
        if not bbox and poly:
            pts = [tuple(map(_num, p.split(","))) for p in poly.group(1).split()]
            dx = _num(poly.group(2)) if poly.group(2) else 0
            dy = _num(poly.group(3)) if poly.group(3) else 0
            xs, ys = [p[0] + dx for p in pts], [p[1] + dy for p in pts]
            bbox = (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
        circ = re.match(r'\s*<circle[^>]*?r="([\d.]+)"', body)
        if not bbox and circ:
            rr = _num(circ.group(1))
            bbox = (-rr, -rr, 2 * rr, 2 * rr)
        fo = re.search(r'<foreignObject width="([\d.]+)" height="([\d.]+)"', body)
        exact = bbox is not None
        if not bbox and fo:
            fw, fh = _num(fo.group(1)), _num(fo.group(2))
            bbox = (-fw / 2 - 12, -fh / 2 - 10, fw + 24, fh + 20)
        shape_part = body.split('<g class="label"')[0]
        pth = re.search(r'<path d="([^"]+)"', shape_part)
        if not exact and pth and not re.search(r"[a-z]", re.sub(r"e-?\d", "", pth.group(1))):   # absolute commands only
            nums = list(map(_num, re.findall(r"-?\d+(?:\.\d+)?(?:e-?\d+)?", pth.group(1))))
            xs, ys = nums[0::2], nums[1::2]
            if xs and ys:
                bbox = (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
        if not bbox:
            raise Unsupported(f"cannot find the size of node {nid}")
        lab = re.search(r'<span class="nodeLabel"[^>]*>(.*?)</span>', body, re.S)
        role = next((ROLE_OF_CLASS[c] for c in classes if c in ROLE_OF_CLASS), "box")
        x, y = tx + bbox[0] - vx, ty + bbox[1] - vy
        geom[nid] = (x, y, bbox[2], bbox[3])
        prims.append({"k": "box", "id": nid, "x": x, "y": y, "w": bbox[2], "h": bbox[3],
                      "shape": shapes.get(nid, "RECTANGLE"), "role": role,
                      "text": label_paras(lab.group(1)) if lab else rich(nid), "size": 11})
    if not geom:
        raise Unsupported("no flowchart nodes found in the SVG; re-render it with render.sh")

    labels = {}
    for m in re.finditer(r'<g class="edgeLabel"(?: transform="translate\(([-\d.]+),\s*([-\d.]+)\)")?>\s*<g class="label" data-id="([^"]+)"', svg):
        body = svg[m.end():m.end() + 1500]
        lab = re.search(r'<span class="edgeLabel"[^>]*>(.*?)</span>', body, re.S) or \
            re.search(r'<p>(.*?)</p>', body, re.S)
        if lab and re.sub(r"<[^>]+>", "", lab.group(1)).strip() and m.group(1):
            labels[m.group(3)] = (label_paras(lab.group(1)), _num(m.group(1)) - vx, _num(m.group(2)) - vy)

    for m in re.finditer(r'<path [^>]*data-edge="true"[^>]*>', svg):
        tag = m.group(0)
        pts_m = re.search(r'data-points="([^"]+)"', tag)
        did = re.search(r'data-id="([^"]+)"', tag)
        if not pts_m:
            notes.append("an edge had no data-points and was skipped")
            continue
        pts = [(p["x"] - vx, p["y"] - vy) for p in json.loads(base64.b64decode(pts_m.group(1)))]
        src, tgt = nearest(geom, pts[0]), nearest(geom, pts[-1])
        if src == tgt:
            notes.append(f"edge {did.group(1) if did else '?'} loops back to {src} and was skipped")
            continue
        cls = re.search(r'class="([^"]+)"', tag).group(1)
        dash = "DOT" if "dotted" in cls else ("DASH" if "dashed" in cls else "SOLID")
        thick = "edge-thickness-thick" in cls
        lab = labels.get(did.group(1)) if did else None
        prims.append({"k": "edge", "src": src, "tgt": tgt, "dash": dash, "weight": 1.5 if thick else 0.75,
                      "end_arrow": "marker-end" in tag, "start_arrow": "marker-start" in tag,
                      "label": lab[0] if lab else None, "label_xy": (lab[1], lab[2]) if lab else None,
                      "size": 10})
    return prims, W, H, notes


def nearest(geom, pt):
    px, py = pt

    def dist(g):
        x, y, w, h = g
        dx = max(x - px, 0, px - (x + w))
        dy = max(y - py, 0, py - (y + h))
        return dx * dx + dy * dy
    return min(geom, key=lambda k: dist(geom[k]))


# ------------------------------------------------------------------ sequence
MSG = re.compile(r"^\s*([A-Za-z0-9_]+)\s*(-->>|->>|-->|->|--x|-x|--\)|-\))\s*([+-]?)([A-Za-z0-9_]+)\s*:\s*(.*)$")


def sequence(mmd):
    parts, labels, steps, autonum = [], {}, [], False
    for raw in mmd.splitlines():
        s = raw.strip()
        if not s or s.startswith("%%") or s == "sequenceDiagram":
            continue
        if s == "autonumber":
            autonum = True
            continue
        m = re.match(r"^(participant|actor)\s+([A-Za-z0-9_]+)(?:\s+as\s+(.+))?$", s)
        if m:
            parts.append(m.group(2))
            labels[m.group(2)] = (m.group(3) or m.group(2)).strip()
            continue
        m = MSG.match(s)
        if m:
            a, arrow, _, b, text = m.groups()
            for p in (a, b):
                if p not in labels:
                    parts.append(p)
                    labels[p] = p
            steps.append(("msg", a, b, arrow, text.strip()))
            continue
        m = re.match(r"^Note\s+(over|left of|right of)\s+([A-Za-z0-9_]+)(?:\s*,\s*([A-Za-z0-9_]+))?\s*:\s*(.*)$", s, re.I)
        if m:
            steps.append(("note", m.group(1).lower(), m.group(2), m.group(3), m.group(4).strip()))
            continue
        m = re.match(r"^(loop|alt|opt|par|critical|rect)\b\s*(.*)$", s)
        if m:
            steps.append(("open", m.group(1), m.group(2)))
            continue
        if re.match(r"^(else|and)\b", s):
            steps.append(("else", s))
            continue
        if s == "end":
            steps.append(("close",))
            continue
    if len(parts) < 2 or not any(t[0] == "msg" for t in steps):
        raise Unsupported("a sequence diagram needs at least two participants and one message")

    LANE, HB_W, HB_H, STEP, FS = 110.0, 96.0, 30.0, 26.0, 10
    cx = {p: LANE * (i + 0.5) for i, p in enumerate(parts)}
    W = LANE * len(parts)
    prims, n, y, frames = [], 0, HB_H + 22, []
    for p in parts:
        prims.append({"k": "box", "id": "p_" + p, "x": cx[p] - HB_W / 2, "y": 0, "w": HB_W, "h": HB_H,
                      "role": "ext", "text": rich(labels[p]), "size": FS})
    for st in steps:
        if st[0] == "msg":
            _, a, b, arrow, text = st
            n += 1
            lab = f"{n}. {text}" if autonum else text
            dash = "DOT" if arrow.startswith("--") else "SOLID"
            if a == b:
                x = cx[a]
                prims += [{"k": "line", "pts": [(x, y - 5), (x + 14, y - 5)], "dash": dash},
                          {"k": "line", "pts": [(x + 14, y - 5), (x + 14, y + 5)], "dash": dash},
                          {"k": "line", "pts": [(x + 14, y + 5), (x, y + 5)], "dash": dash, "end_arrow": True}]
                prims.append({"k": "label", "x": x + 18, "y": y - 7, "w": LANE * 1.6, "h": 14,
                              "text": rich(lab), "size": FS, "align": "START"})
                y += STEP + 4
                continue
            x1, x2 = cx[a], cx[b]
            prims.append({"k": "line", "pts": [(x1, y), (x2, y)], "dash": dash,
                          "end_arrow": not arrow.endswith("x")})
            lo, hi = min(x1, x2), max(x1, x2)
            tw = max(hi - lo, len(lab) * 0.55 * FS + 6)
            lx = min(max((lo + hi) / 2 - tw / 2, 0), W - tw)
            prims.append({"k": "label", "x": lx, "y": y - 15, "w": tw, "h": 13, "text": rich(lab), "size": FS})
            y += STEP
        elif st[0] == "note":
            _, where, p1, p2, text = st
            if where == "over":
                lo = cx[p1] - HB_W / 2
                hi = (cx[p2] if p2 else cx[p1]) + HB_W / 2
            elif where == "left of":
                lo, hi = cx[p1] - LANE, cx[p1] - 6
            else:
                lo, hi = cx[p1] + 6, cx[p1] + LANE
            prims.append({"k": "box", "x": max(lo, 0), "y": y - 10, "w": min(hi, W) - max(lo, 0), "h": 22,
                          "role": "note_fill", "text": rich(text), "size": FS})
            y += STEP + 2
        elif st[0] == "open":
            frames.append((y - 18, st[1], st[2]))
            y += 8
        elif st[0] == "else":
            prims.append({"k": "label", "x": 4, "y": y - 14, "w": W / 2, "h": 12,
                          "text": rich("[" + st[1].split(None, 1)[-1] + "]"), "size": FS, "align": "START"})
            y += 6
        elif st[0] == "close" and frames:
            top, kw, text = frames.pop()
            prims.append({"k": "zone", "x": 2, "y": top, "w": W - 4, "h": y - top - 8, "role": None,
                          "outline": "outline", "dash": "DASH", "text": rich(f"**{kw}** {text}".strip()), "size": FS})
    bottom = y
    for p in parts:
        prims.append({"k": "line", "pts": [(cx[p], HB_H), (cx[p], bottom)], "weight": 1})
    return prims, W, bottom + 4, []


# ------------------------------------------------------------------ print-diagram SVG
def svg_role(fill, palette):
    f = (fill or "").upper()
    for role, hexes in palette.items():
        if f in hexes:
            return role
    return "box"


PRINT_PALETTE = {"zone": {"#EAF3FB", "#EEF5F0"}, "box": {"#FFFFFF"}, "ext": {"#F2F2F2"},
                 "data": {"#CFE2F3", "#CFE3D6", "#DCEBF7"}}


def print_svg(svg, palette=PRINT_PALETTE):
    if 'data-generator="print-diagram"' not in svg[:3000]:
        raise Unsupported("not a print-diagram SVG")
    vb = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', svg)
    vx, vy, W, H = map(float, vb.groups())
    body = re.sub(r"<title>.*?</title>|<desc>.*?</desc>", "", svg, flags=re.S)
    prims, notes = [], []
    pos = 0
    tok = re.compile(r"<g>(.*?)</g>|<rect ([^>]*)/>|<text ([^>]*)>(.*?)</text>|<line ([^>]*)/>", re.S)

    def attrs(s):
        return dict(re.findall(r'([a-zA-Z0-9\-]+)="([^"]*)"', s))

    def text_item(a, content):
        size = float(a.get("font-size", 9))
        return {"x": float(a["x"]), "y": float(a["y"]), "size": size, "bold": a.get("font-weight") == "bold",
                "anchor": a.get("text-anchor", "start"), "text": html.unescape(content)}

    first_rect = True
    for m in tok.finditer(body):
        if m.group(1) is not None:                          # a box: rect plus its lines of text
            inner = m.group(1)
            r = re.search(r"<rect ([^>]*)/>", inner)
            if not r:
                continue
            a = attrs(r.group(1))
            lines = [text_item(attrs(t[0]), t[1]) for t in re.findall(r"<text ([^>]*)>(.*?)</text>", inner, re.S)]
            size = lines[0]["size"] if lines else 9
            bold_first = bool(lines) and lines[0]["bold"] and len(lines) > 1
            if bold_first:
                txt = "**" + lines[0]["text"] + "**\n" + " ".join(l["text"] for l in lines[1:] if l["text"])
            else:
                txt = " ".join(l["text"] for l in lines if l["text"])
            prims.append({"k": "box", "id": f"b{len(prims)}", "x": float(a["x"]) - vx, "y": float(a["y"]) - vy,
                          "w": float(a["width"]), "h": float(a["height"]),
                          "role": svg_role(a.get("fill"), palette), "text": rich(txt), "size": size})
        elif m.group(2) is not None:                        # a bare rect: boundary or panel
            a = attrs(m.group(2))
            if float(a.get("width", 0)) >= W - 2 and float(a.get("height", 0)) >= H - 2 and first_rect:
                first_rect = False
                continue                                    # the white page background
            first_rect = False
            role = svg_role(a.get("fill"), palette)
            prims.append({"k": "zone" if role == "zone" else "box", "x": float(a["x"]) - vx,
                          "y": float(a["y"]) - vy, "w": float(a["width"]), "h": float(a["height"]),
                          "role": role, "weight": float(a.get("stroke-width", 0.8)),
                          "shape": "RECTANGLE" if role == "zone" else "ROUND_RECTANGLE", "text": None})
        elif m.group(3) is not None:                        # free text: headings and panel titles
            t = text_item(attrs(m.group(3)), m.group(4))
            est = len(t["text"]) * 0.55 * t["size"]
            x = t["x"] - vx - (est / 2 if t["anchor"] == "middle" else est if t["anchor"] == "end" else 0)
            prims.append({"k": "label", "x": x, "y": t["y"] - vy - t["size"], "w": est + 4,
                          "h": t["size"] * 1.25, "text": rich(("**%s**" if t["bold"] else "%s") % t["text"]),
                          "size": t["size"], "align": "CENTER" if t["anchor"] == "middle" else "START"})
        elif m.group(5) is not None:
            a = attrs(m.group(5))
            x1, y1, x2, y2 = (float(a[k]) for k in ("x1", "y1", "x2", "y2"))
            if x1 != x2 and y1 != y2:
                notes.append("a diagonal line was skipped")
                continue
            prims.append({"k": "line", "pts": [(x1 - vx, y1 - vy), (x2 - vx, y2 - vy)],
                          "weight": float(a.get("stroke-width", 0.8))})
    if not any(p["k"] == "box" for p in prims):
        raise Unsupported("no boxes found in the print-diagram SVG")
    return prims, W, H, notes

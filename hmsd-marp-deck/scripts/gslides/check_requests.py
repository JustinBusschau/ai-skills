#!/usr/bin/env python3
"""Check generated Google Slides request batches before anything is sent.

Usage: python3 -I -B check_requests.py <out-dir> --profile <deck>.gslides.json [--created-by <manifest.json> ...]

Exit 0 when every batch is safe to send, 1 with a list of problems otherwise.
It checks the rules the export depends on:
  - every request is of a type this checker knows how to check; any other type is refused
  - every object ID is valid (5 to 50 characters), unique, and starts with the profile's prefix
  - the export deletes or edits only objects it created (so no existing slide is touched), and
    replaceAllText names the slides it may change, all of them created by the export
  - the only existing objects referenced are the profile's model and divider slides, as sources to copy
  - text is never inserted empty, and a table cell is only cleared after text was inserted into it
  - every new shape, line, and slide element lies on the page
  - no font is smaller than the profile's minimum for its kind of text (body, table, or diagram),
    using the text kinds in the manifest; text the manifest does not list is held to the smallest minimum
  - no batch is larger than the profile's limit

Fix batches written after an export (Step 5) and deletes before a re-export (Step 9) act on slides an
earlier run created. Pass that run's manifest with --created-by, so those objects count as created.
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slides_lib import ID_RE, ProfileError, created_geometry, load_profile  # noqa: E402

MAX_SCALE = 5             # a larger scale on a move is almost always a mistake
SLACK = 12700 * 8         # text boxes extend past their area by their padding

CREATES = ("createShape", "createLine", "createSlide", "createTable")
KNOWN = {"deleteObject", "updatePageElementTransform", "updateShapeProperties", "updateLineProperties",
         "insertText", "deleteText", "updateTextStyle", "updateParagraphStyle", "createParagraphBullets",
         "updateTableCellProperties", "updateTableColumnProperties", "updateTableRowProperties",
         "updateTableBorderProperties", "replaceAllText", "insertTableRows", "insertTableColumns",
         "deleteTableRow", "deleteTableColumn", "duplicateObject", "groupObjects", "updateSlidesPosition",
         *CREATES}


def object_refs(req):
    """(kind, objectId) pairs a request acts on, other than IDs it creates."""
    (name, body), = req.items()
    out = []
    if name in ("deleteObject", "updatePageElementTransform", "updateShapeProperties", "updateLineProperties",
                "insertText", "deleteText", "updateTextStyle", "updateParagraphStyle", "createParagraphBullets",
                "updateTableCellProperties", "updateTableColumnProperties", "updateTableRowProperties",
                "updateTableBorderProperties"):
        if "objectId" in body:
            out.append((name, body["objectId"]))
    if name in ("insertTableRows", "insertTableColumns", "deleteTableRow", "deleteTableColumn"):
        out.append((name, body["tableObjectId"]))
    if name == "duplicateObject":
        out.append(("duplicateSource", body["objectId"]))
    if name == "groupObjects":
        out += [(name, c) for c in body["childrenObjectIds"]]
    if name == "updateSlidesPosition":
        out += [(name, s) for s in body["slideObjectIds"]]
    if name in ("createShape", "createLine", "createTable"):
        out.append(("page", body["elementProperties"]["pageObjectId"]))
    if name == "replaceAllText":
        out += [("page", s) for s in body.get("pageObjectIds", [])]
    for k in ("startConnection", "endConnection"):
        c = body.get("lineProperties", {}).get(k)
        if c:
            out.append((name, c["connectedObjectId"]))
    return out


def created_ids(req):
    (name, body), = req.items()
    if name in CREATES:
        ids = [body["objectId"]]
        ids += [m["objectId"] for m in body.get("placeholderIdMappings", [])]
        return ids
    if name == "duplicateObject":
        return list(body.get("objectIds", {}).values())
    if name == "groupObjects":
        return [body["groupObjectId"]]
    return []


NOTES_EDITS = ("insertText", "deleteText", "updateTextStyle", "updateParagraphStyle")


def check(batches, profile, notes_ids=None, text_kinds=None, earlier=()):
    """notes_ids: {slide_id: speakerNotesObjectId} for slides this export (or an earlier one in
    `earlier`) created; the notes step may edit those notes boxes and no others.
    text_kinds: object ID -> body, table, or diagram, from the manifest, for the font-size minimums.
    earlier: manifests of earlier runs whose slides and objects these batches may act on."""
    problems = []
    notes_map = dict(notes_ids or {})
    notes_ids = set(notes_map.values())
    text_kinds = dict(text_kinds or {})
    prefix = profile["id_prefix"]
    pw, ph = profile["page_size_emu"]
    min_size = profile["min_size_pt"]
    smallest = min(min_size.values())
    sources = set()
    for key in ("model_slide", "table_carrier", "divider"):
        if profile.get(key):
            sources.add(profile[key]["slide_id"])
    seen, pages = set(), set()
    for m in earlier:
        seen |= set(m.get("created_ids", []))
        pages |= {s["slide_id"] for s in m.get("slides", [])}
        text_kinds.update(m.get("text_kinds", {}))
    earlier_ids = set(seen)
    geom = {}
    for m in earlier:
        geom.update(m.get("geometry", {}))
    for b in batches:
        geom.update(created_geometry(b))
    if len(notes_ids) != len(notes_map):
        problems.append("two slides share one notes ID in the notes IDs file; read each slide's own notes ID")
    if not any(batches):
        problems.append("no requests to check: the export produced nothing")
    filled_cells = set()
    for bi, reqs in enumerate(batches, 1):
        if len(reqs) > profile["max_requests_per_batch"]:
            problems.append(f"batch {bi} has {len(reqs)} requests, more than the limit of "
                            f"{profile['max_requests_per_batch']}")
        for ri, req in enumerate(reqs):
            where = f"batch {bi} request {ri}"
            if len(req) != 1:
                problems.append(f"{where}: a request must have exactly one key")
                continue
            (name, body), = req.items()
            if name not in KNOWN:
                problems.append(f"{where}: {name} is not a request type this checker knows, so it is refused; "
                                "it could change slides the export did not create")
                continue
            if name == "replaceAllText" and not body.get("pageObjectIds"):
                problems.append(f"{where}: replaceAllText without pageObjectIds would change every slide in the deck")
            for oid in created_ids(req):
                if not ID_RE.match(oid):
                    problems.append(f"{where}: object ID {oid!r} must be 5 to 50 letters, digits, '_', '-' or ':'")
                if not oid.startswith(prefix + "_"):
                    problems.append(f"{where}: object ID {oid!r} does not start with the prefix {prefix}_")
                if oid in earlier_ids:
                    problems.append(f"{where}: object ID {oid!r} belongs to an earlier export; use a new id_prefix")
                elif oid in seen:
                    problems.append(f"{where}: object ID {oid!r} is created twice")
                seen.add(oid)
                if name in ("createSlide",) or (name == "duplicateObject" and body["objectId"] in sources
                                                and oid == body["objectIds"].get(body["objectId"])):
                    pages.add(oid)
            for kind, oid in object_refs(req):
                if kind == "duplicateSource":
                    if oid not in seen and oid not in sources:
                        problems.append(f"{where}: copies {oid!r}, which is neither created by this export "
                                        "nor a model or divider slide named in the profile")
                    continue
                if kind == "page":
                    if oid not in pages:
                        problems.append(f"{where}: {name} acts on slide {oid!r}, which this export did not create")
                    continue
                if oid in notes_ids and kind in NOTES_EDITS:
                    continue
                if oid not in seen:
                    problems.append(f"{where}: {kind} acts on {oid!r}, which this export did not create")
            if name == "insertText":
                if not body.get("text"):
                    problems.append(f"{where}: insertText with empty text is rejected by the API")
                if "cellLocation" in body:
                    c = body["cellLocation"]
                    filled_cells.add((body["objectId"], c["rowIndex"], c["columnIndex"]))
            if name == "insertText" and "cellLocation" not in body:
                filled_cells.add((body["objectId"], None, None))
            if name == "deleteText" and "cellLocation" in body:
                c = body["cellLocation"]
                if (body["objectId"], c["rowIndex"], c["columnIndex"]) not in filled_cells:
                    problems.append(f"{where}: clears a table cell without inserting text first; "
                                    "the API rejects deleteText on an empty cell")
            if name == "deleteText" and body["objectId"] in notes_ids and \
                    (body["objectId"], None, None) not in filled_cells:
                problems.append(f"{where}: clears a notes box without inserting text first; "
                                "the API rejects deleteText on empty text")
            if name in ("updateTextStyle",):
                fs = body.get("style", {}).get("fontSize")
                kind = "table" if "cellLocation" in body else text_kinds.get(body.get("objectId"))
                floor = min_size.get(kind, smallest)
                if fs and fs["magnitude"] < floor - 1e-6:
                    problems.append(f"{where}: font size {fs['magnitude']}pt is below the minimum {floor}pt "
                                    f"for {kind or 'text'}")
            if name in ("createShape", "createLine", "createTable"):
                ep = body["elementProperties"]
                t, sz = ep.get("transform", {}), ep.get("size", {})
                x, y = t.get("translateX", 0), t.get("translateY", 0)
                w = sz.get("width", {}).get("magnitude", 0) * t.get("scaleX", 1)
                h = sz.get("height", {}).get("magnitude", 0) * t.get("scaleY", 1)
                if off_page(x, y, w, h, pw, ph):
                    problems.append(f"{where}: {body['objectId']} at ({x / 12700:.0f}, {y / 12700:.0f})pt, "
                                    f"{w / 12700:.0f}x{h / 12700:.0f}pt, lies off the page")
            if name == "updatePageElementTransform":
                problems += [f"{where}: {p}" for p in check_move(body, geom, pw, ph)]
    created_pages = pages
    for sid in notes_map:
        if sid not in created_pages:
            problems.append(f"the notes IDs file names the notes of {sid!r}, a slide this export did not create; "
                            "the notes step may only change the notes of new slides (pass the export's manifest "
                            "with --created-by)")
    return problems


def off_page(x, y, w, h, pw, ph):
    return x < -SLACK or y < -SLACK or x + w > pw + SLACK or y + h > ph + SLACK


def check_move(body, geom, pw, ph):
    """Problems with an updatePageElementTransform. Where the object's creation is known (this run, or an
    earlier manifest's geometry), the new box must lie on the page. Otherwise only bounds are checked:
    an absolute position on the page, a relative move of at most half the page, and a modest scale."""
    oid, t = body["objectId"], body["transform"]
    sx, sy = t.get("scaleX", 1), t.get("scaleY", 1)
    tx, ty = t.get("translateX", 0), t.get("translateY", 0)
    relative = body.get("applyMode") == "RELATIVE"
    if not (0 < abs(sx) <= MAX_SCALE and 0 < abs(sy) <= MAX_SCALE):
        return [f"moves {oid} with scale {sx} x {sy}, outside 0 to {MAX_SCALE}"]
    g = geom.get(oid)
    if g:
        x, y, bw, bh, osx, osy = g
        if relative:
            x, y, nsx, nsy = sx * x + tx, sy * y + ty, sx * osx, sy * osy
        else:
            x, y, nsx, nsy = tx, ty, sx, sy
        if abs(nsx) > MAX_SCALE or abs(nsy) > MAX_SCALE:
            return [f"moves {oid} to scale {nsx} x {nsy}, outside 0 to {MAX_SCALE}"]
        geom[oid] = [x, y, bw, bh, nsx, nsy]
        if off_page(x, y, bw * nsx, bh * nsy, pw, ph):
            return [f"moves {oid} off the page"]
        return []
    if relative:
        if abs(tx) > pw / 2 or abs(ty) > ph / 2:
            return [f"moves {oid} by more than half the page, which would take it off the page; "
                    "use ABSOLUTE with the intended position"]
    elif tx < -SLACK or ty < -SLACK or tx > pw or ty > ph:
        return [f"moves {oid} off the page"]
    return []


def load_batches(out_dir):
    files = sorted(glob.glob(os.path.join(out_dir, "batch-*.json")))
    out = []
    for f in files:
        with open(f) as fh:
            out.append(json.load(fh))
    return out, files


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out_dir")
    ap.add_argument("--profile", required=True)
    ap.add_argument("--notes-ids", help="JSON {slide_id: speakerNotesObjectId} for checking a notes batch")
    ap.add_argument("--created-by", action="append", default=[],
                    help="manifest.json of an earlier run whose slides these batches may change or delete")
    a = ap.parse_args(argv)
    try:
        profile = load_profile(a.profile)
    except ProfileError as e:
        print(e)
        return 1
    batches, files = load_batches(a.out_dir)
    if not files:
        print(f"no batch-NN.json files in {a.out_dir}")
        return 1
    notes = {}
    if a.notes_ids:
        with open(a.notes_ids) as f:
            notes = json.load(f)
    earlier = []
    for path in a.created_by:
        with open(path) as f:
            earlier.append(json.load(f))
    kinds = {}
    own = os.path.join(a.out_dir, "manifest.json")
    if os.path.exists(own):
        with open(own) as f:
            kinds = json.load(f).get("text_kinds", {})
    problems = check(batches, profile, notes, text_kinds=kinds, earlier=earlier)
    total = sum(len(b) for b in batches)
    if problems:
        print(f"{len(problems)} problems in {len(files)} batches ({total} requests):")
        for p in problems[:80]:
            print("  " + p)
        return 1
    print(f"OK: {len(files)} batches, {total} requests")
    return 0


if __name__ == "__main__":
    sys.exit(main())

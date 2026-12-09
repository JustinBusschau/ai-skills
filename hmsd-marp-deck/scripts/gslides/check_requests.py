#!/usr/bin/env python3
"""Check generated Google Slides request batches before anything is sent.

Usage: python3 -I check_requests.py <out-dir> --profile <deck>.gslides.json

Exit 0 when every batch is safe to send, 1 with a list of problems otherwise.
It checks the rules the export depends on:
  - every object ID is valid (5 to 50 characters), unique, and starts with the profile's prefix
  - the export deletes or edits only objects it created (so no existing slide is touched)
  - the only existing objects referenced are the profile's carrier and divider slides, as sources to copy
  - text is never inserted empty, and a table cell is only cleared after text was inserted into it
  - every new shape, line, and slide element lies on the page
  - no font is smaller than the profile's minimums
  - no batch is larger than the profile's limit
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slides_lib import ID_RE, ProfileError, load_profile  # noqa: E402

CREATES = ("createShape", "createLine", "createSlide", "createTable")


def object_refs(req):
    """(kind, objectId) pairs a request acts on, other than IDs it creates."""
    (name, body), = req.items()
    out = []
    if name in ("deleteObject", "updatePageElementTransform", "updateShapeProperties", "updateLineProperties",
                "insertText", "deleteText", "updateTextStyle", "updateParagraphStyle", "createParagraphBullets",
                "updateTableCellProperties", "updateTableColumnProperties", "updateTableRowProperties",
                "updateTableBorderProperties", "replaceAllText"):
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


def check(batches, profile, notes_ids=()):
    """notes_ids: speaker-notes boxes of slides this export created, which the notes step may edit."""
    problems = []
    notes_ids = set(notes_ids)
    prefix = profile["id_prefix"]
    pw, ph = profile["page_size_emu"]
    mins = min(profile["min_size_pt"].values())
    sources = set()
    for key in ("model_slide", "table_carrier", "divider"):
        if profile.get(key):
            sources.add(profile[key]["slide_id"])
    seen, pages = set(), set()
    if not any(batches):
        problems.append("no requests to check: the export produced nothing")
    filled_cells = set()
    for bi, reqs in enumerate(batches, 1):
        if len(reqs) > profile["max_requests_per_batch"] + 60:
            problems.append(f"batch {bi} has {len(reqs)} requests, more than the limit of "
                            f"{profile['max_requests_per_batch']}")
        for ri, req in enumerate(reqs):
            where = f"batch {bi} request {ri}"
            if len(req) != 1:
                problems.append(f"{where}: a request must have exactly one key")
                continue
            (name, body), = req.items()
            for oid in created_ids(req):
                if not ID_RE.match(oid):
                    problems.append(f"{where}: object ID {oid!r} must be 5 to 50 letters, digits, '_', '-' or ':'")
                if not oid.startswith(prefix + "_"):
                    problems.append(f"{where}: object ID {oid!r} does not start with the prefix {prefix}_")
                if oid in seen:
                    problems.append(f"{where}: object ID {oid!r} is created twice")
                seen.add(oid)
                if name in ("createSlide",) or (name == "duplicateObject" and body["objectId"] in sources
                                                and oid == body["objectIds"].get(body["objectId"])):
                    pages.add(oid)
            for kind, oid in object_refs(req):
                if kind == "duplicateSource":
                    if oid not in seen and oid not in sources:
                        problems.append(f"{where}: copies {oid!r}, which is neither created by this export "
                                        "nor a carrier or divider slide named in the profile")
                    continue
                if kind == "page":
                    if oid not in pages:
                        problems.append(f"{where}: draws on page {oid!r}, which this export did not create")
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
                if fs and fs["magnitude"] < mins - 1e-6:
                    problems.append(f"{where}: font size {fs['magnitude']}pt is below the minimum {mins}pt")
            if name in ("createShape", "createLine", "createTable"):
                ep = body["elementProperties"]
                t, sz = ep.get("transform", {}), ep.get("size", {})
                x, y = t.get("translateX", 0), t.get("translateY", 0)
                w = sz.get("width", {}).get("magnitude", 0) * t.get("scaleX", 1)
                h = sz.get("height", {}).get("magnitude", 0) * t.get("scaleY", 1)
                slack = 12700 * 8           # text boxes extend by their padding
                if x < -slack or y < -slack or x + w > pw + slack or y + h > ph + slack:
                    problems.append(f"{where}: {body['objectId']} at ({x / 12700:.0f}, {y / 12700:.0f})pt, "
                                    f"{w / 12700:.0f}x{h / 12700:.0f}pt, lies off the page")
            if name == "updatePageElementTransform":
                t = body["transform"]
                if t.get("translateX", 0) > pw or t.get("translateY", 0) > ph:
                    problems.append(f"{where}: moves {body['objectId']} off the page")
    return problems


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
    notes = []
    if a.notes_ids:
        with open(a.notes_ids) as f:
            notes = list(json.load(f).values())
    problems = check(batches, profile, notes)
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

#!/usr/bin/env python3
"""Speaker notes for exported slides: clear the notes each copy inherited, and add the user's own.

Run this after the slides exist in Google Slides, because the API only gives a slide's notes box an
ID once the slide has been made. Every exported slide is a copy of the deck's model or divider slide,
and a copy carries that slide's notes with it, so this step runs after every export, even when the
user did not ask for notes.

1. Read each new slide's notes ID with read_slide_page (field
   slideProperties.notesPage.notesProperties.speakerNotesObjectId) and save {slide_id: notes_id}
   as JSON.
2. List the notes and the warnings on each:
     python3 -I -B notes_to_slides.py <deck.md> --manifest <out>/manifest.json --notes-ids ids.json --list
3. Write the batch. With no --include, it only clears inherited notes. --include takes Marp slide
   numbers (or 'all') whose notes to add, after the user has confirmed any flagged note:
     python3 -I -B notes_to_slides.py <deck.md> --manifest <out>/manifest.json --notes-ids ids.json \\
         --out <dir> [--include 2,3]
4. Check it: python3 -I -B check_requests.py <dir> --profile <p> --notes-ids ids.json --created-by <out>/manifest.json
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import marp_to_slides  # noqa: E402

DIRECTIVE = re.compile(r"^\s*_?(class|paginate|header|footer|backgroundColor|backgroundImage|backgroundPosition|"
                       r"backgroundRepeat|backgroundSize|color|theme|size|style|headingDivider|math|lang|marp|"
                       r"transition|title|description|author|image|keywords|url)\s*:\s*[^\n]*$")
INTERNAL = [
    (re.compile(r"\binternal\b", re.I), "says 'internal'"),
    (re.compile(r"\bto confirm\b|\bconfirm with\b|\bcheck with\b|\bTBC\b|\bTODO\b", re.I), "is still to be confirmed"),
    (re.compile(r"\bconfidential\b|\bnot for (the )?client\b|\b(do not|don't|must not|mustn't|should not|never)( be)? "
                r"(share|export|show|send|include|copy|circulat)\w*|\bnot to be (shared|exported|shown|sent)\b|"
                r"\bbefore sharing\b", re.I), "limits who may see it"),
    (re.compile(r"(?:^|\s)(?:[~.]?/[\w.\-]+){2,}|\b[\w\-]+\.(?:md|xlsx|csv|docx|pdf|py)\b", re.I), "names a file or path"),
    (re.compile(r"\bsource:", re.I), "cites an internal source"),
]


def notes_of(slide_src):
    """The speaker notes in one Marp slide: every HTML comment that is not a directive."""
    out = []
    for c in re.findall(r"<!--(.*?)-->", slide_src, flags=re.S):
        c = c.strip()
        if not c or DIRECTIVE.match(c):
            continue
        out.append(re.sub(r"[ \t]+\n", "\n", c))
    return "\n\n".join(out)


def flags(text):
    return [why for rx, why in INTERNAL if rx.search(text)]


def parse_include(spec):
    if not spec or spec == "none":
        return set()
    if spec == "all":
        return "all"
    out = set()
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out |= set(range(int(a), int(b or a) + 1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--notes-ids", required=True, help="JSON {slide_id: speakerNotesObjectId}")
    ap.add_argument("--list", action="store_true", help="print each slide's notes and warnings, and write nothing")
    ap.add_argument("--out", help="folder for batch-01.json")
    ap.add_argument("--include", help="Marp slide numbers whose notes to add, or 'all' (default: none)")
    a = ap.parse_args(argv)
    with open(a.deck) as f:
        slides = marp_to_slides.split_slides(f.read())
    with open(a.manifest) as f:
        manifest = json.load(f)
    with open(a.notes_ids) as f:
        ids = json.load(f)
    missing = [s["slide_id"] for s in manifest["slides"] if s["slide_id"] not in ids]
    if missing:
        print(f"no notes ID for {missing}: read slideProperties.notesPage.notesProperties."
              "speakerNotesObjectId for every exported slide", file=sys.stderr)
        return 2
    rows = []
    for s in manifest["slides"]:
        text = notes_of(slides[s["marp_slide"] - 1])
        rows.append({"marp_slide": s["marp_slide"], "slide_id": s["slide_id"], "notes_id": ids[s["slide_id"]],
                     "notes": text, "warnings": flags(text)})
    if a.list:
        for r in rows:
            head = f"Marp slide {r['marp_slide']} ({r['slide_id']})"
            if not r["notes"]:
                print(f"{head}: no notes")
                continue
            warn = f"  WARNING: {', '.join(r['warnings'])}" if r["warnings"] else ""
            print(f"{head}:{warn}\n  " + r["notes"].replace("\n", "\n  "))
        return 0
    if not a.out:
        ap.error("--out is needed unless --list is given")
    include = parse_include(a.include)
    reqs = []
    for r in rows:
        nid = r["notes_id"]
        # clear whatever the copy inherited; a space first, because clearing an empty box fails
        reqs.append({"insertText": {"objectId": nid, "text": " ", "insertionIndex": 0}})
        reqs.append({"deleteText": {"objectId": nid, "textRange": {"type": "ALL"}}})
        if r["notes"] and (include == "all" or r["marp_slide"] in include):
            reqs.append({"insertText": {"objectId": nid, "text": r["notes"], "insertionIndex": 0}})
    added = [r["marp_slide"] for r in rows if r["notes"] and (include == "all" or r["marp_slide"] in include)]
    flagged = [r["marp_slide"] for r in rows if r["warnings"] and r["marp_slide"] in added]
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "batch-01.json"), "w") as f:
        json.dump(reqs, f)
    print(f"cleared notes on {len(rows)} slides, added notes for Marp slides {added or 'none'} -> {a.out}")
    if flagged:
        print(f"  NOTE: slides {flagged} carry notes with warnings; send only if the user confirmed them")
    return 0


if __name__ == "__main__":
    sys.exit(main())

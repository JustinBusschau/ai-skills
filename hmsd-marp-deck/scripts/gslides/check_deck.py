#!/usr/bin/env python3
"""Check the live Google deck's slide order against the profile before sending, and between batches.

The batches use absolute slide positions taken from the profile, and the revision guard only proves
that nobody changed the deck since the revision was read. So read the slide order and the revision in
the same call, and run this on what came back:

  read_presentation with fields revisionId,slides.objectId  ->  save the reply as <scratch>/deck-0.json

Before the first batch:
  python3 -I -B check_deck.py <scratch>/deck-0.json --profile <deck>.gslides.json
It confirms the slide to insert after, the model slide, and the divider are where the profile says,
and that no slide uses this export's ID prefix. Send the first batch with the revisionId it prints.

Before each later batch, and after the last one, read the same fields again into deck-N.json and run:
  python3 -I -B check_deck.py <scratch>/deck-N.json --profile <p> --baseline <scratch>/deck-0.json \\
      --manifest <out>/manifest.json
It confirms that, apart from this export's slides, the deck is exactly as it was before the first
batch, and that this export's slides sit straight after the slide to insert after, in order. Send the
next batch with the revisionId it prints. Exit 0 when the deck is as expected, 1 with problems otherwise.

The file is the read_presentation reply ({"revisionId": ..., "slides": [{"objectId": ...}]}). A reply
without a revisionId fails, because the next batch must be guarded by the revision read with the order.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slides_lib import ProfileError, load_profile  # noqa: E402


def slide_ids(data):
    if isinstance(data, list):
        return [s if isinstance(s, str) else s["objectId"] for s in data]
    return [s["objectId"] for s in data.get("slides", [])]


def check(current, profile, baseline=None, manifest=None):
    """current, baseline: slide IDs in deck order. Returns a list of problems (empty when as expected)."""
    problems = []
    if baseline is None:
        want = [("insert_index", profile["insert_index"], profile["insert_after_slide_id"])]
        for key in ("model_slide", "table_carrier", "divider"):
            if profile.get(key):
                want.append((f"{key}.index", profile[key]["index"], profile[key]["slide_id"]))
        for field, idx, sid in want:
            at = current[idx] if 0 <= idx < len(current) else None
            if at != sid:
                where = current.index(sid) if sid in current else None
                problems.append(f"{field} is {idx}, but {sid!r} is " +
                                (f"at {where} now" if where is not None else "not in the deck") +
                                "; the deck changed since the profile was read, so update the profile and "
                                "generate again")
        clash = [s for s in current if s.startswith(profile["id_prefix"] + "_")]
        if clash:
            problems.append(f"slides already use the prefix {profile['id_prefix']}_ ({clash[:3]}); choose a new id_prefix")
        return problems
    ours = [s["slide_id"] for s in manifest["slides"]]
    rest = [s for s in current if s not in set(ours)]
    if rest != baseline:
        added = [s for s in rest if s not in baseline]
        gone = [s for s in baseline if s not in rest]
        problems.append("the deck changed since the first batch was checked "
                        f"(added {added[:5]}, removed {gone[:5]}, or reordered); stop and ask the user")
        return problems
    present = [s for s in ours if s in current]
    anchor = profile["insert_after_slide_id"]
    start = current.index(anchor) + 1
    if current[start:start + len(present)] != present:
        problems.append(f"this export's slides are not straight after {anchor!r} in order: found "
                        f"{current[start:start + len(present)]}, expected {present}")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck_json")
    ap.add_argument("--profile", required=True)
    ap.add_argument("--baseline", help="deck JSON read before the first batch")
    ap.add_argument("--manifest", help="manifest.json of this export (needed with --baseline)")
    a = ap.parse_args(argv)
    if bool(a.baseline) != bool(a.manifest):
        ap.error("--baseline and --manifest go together")
    try:
        profile = load_profile(a.profile)
    except ProfileError as e:
        print(e)
        return 1
    with open(a.deck_json) as f:
        data = json.load(f)
    current = slide_ids(data)
    if not current:
        print(f"no slides in {a.deck_json}: read the fields revisionId,slides.objectId")
        return 1
    baseline = manifest = None
    if a.baseline:
        with open(a.baseline) as f:
            baseline = slide_ids(json.load(f))
        with open(a.manifest) as f:
            manifest = json.load(f)
    problems = check(current, profile, baseline, manifest)
    if problems:
        print(f"{len(problems)} problems:")
        for p in problems:
            print("  " + p)
        return 1
    rev = data.get("revisionId") if isinstance(data, dict) else None
    print("OK: the deck is as expected" + (f"; send the next batch with requiredRevisionId {rev}" if rev else
                                           "; no revisionId in the file, so read it in the same call and run again"))
    return 0 if rev else 1


if __name__ == "__main__":
    sys.exit(main())

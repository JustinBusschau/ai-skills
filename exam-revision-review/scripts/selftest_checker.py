#!/usr/bin/env python3
"""Self-test for check_revision_output.py.

Builds small fixtures for a non-beekeeping subject (fluid dynamics) in a
temporary folder, checks that clean files pass, then breaks each one on
purpose and checks that the matching error appears. Run with:

  python3 -B selftest_checker.py

Exit code 0 means every case behaved as expected. Writes nothing outside the
temporary folder.
"""

import os
import struct
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKER = os.path.join(HERE, "check_revision_output.py")
BEE_PROFILE = os.path.join(os.path.dirname(HERE), "references", "profiles", "bbka-beekeeping.md")

PROFILE = """---
subject: Fluid dynamics
qualification: Year 2 Fluid Mechanics
authority: The university examinations board
authority_sources:
  - the module specification
jurisdiction: none
unit_label: Unit
item_label: learning outcome
file_prefix: FM<n>
output_folder: Units/Unit <n>/
syllabus: none
past_papers: none
reading_list: none
standards_output: none
standards_image: none
official_image_sources:
  - the module handbook
anki_deck_name: Fluid Mechanics Unit <n>
leak_check_terms:
  - Reynolds number
allow_terms:
---
"""


def png(path, w, h):
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\x00" * w for _ in range(h))
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(data)


NOTES = ["# Unit 2 · Item 2.3 · Describe laminar and turbulent flow in a circular pipe", "",
         "## Cover and recall", "", "Answer these three cold, before you read anything below.", "",
         "1. What value of the Reynolds number marks the usual onset of turbulence in a pipe?",
         "2. What shape is the laminar velocity profile?", "3. Why does turbulence raise the friction loss?", "",
         "## 1. Laminar and turbulent flow", ""]
NOTES += ["Flow in a pipe is laminar when viscous forces dominate, and the fluid moves in smooth layers."] * 40
NOTES += ["", "![Laminar velocity profile](images/FM2_Pipe_Profile_labelled.png)",
          "*A parabolic profile, fastest on the centre line.*", ""]
NOTES += ["Turbulent flow mixes the layers, which flattens the profile and raises the wall shear stress."] * 70

SHEET = ["# Unit 2 · Item 2.3 · Describe laminar and turbulent flow in a circular pipe", "",
         "**Currency:** Time-sensitive facts in this sheet are current at 1 August 2026.", "",
         "## Be certain", "", "- Laminar pipe flow below a Reynolds number of about **2300**.", "",
         "## Traps", "",
         "- **Trap:** turbulence starts at exactly 2300 → **Correct:** transition happens over a range, because disturbances matter."]

RECAP = ["# Unit 2 block A: pipe flow", "", "| Item | Requirement | Section below |", "|---|---|---|",
         "| 2.3 | Describe laminar and turbulent flow | 1 |", "", "## Cover and recall", "", "1. Define the Reynolds number.", "",
         "## 1. Flow regimes", "", "| Regime | Profile |", "|---|---|", "| Laminar | Parabolic |", "",
         "## Self-test", "", "Define the Reynolds number. (2 marks)", "", "<details>", "<summary>Answer</summary>", "",
         "Inertial over viscous forces.", "</details>", "", "## Take away", "", "1. Laminar profiles are parabolic.", ""]

ANKI = ["#separator:Tab", "#html:false", "#tags column:3", "#deck column:4",
        "What shape is the laminar velocity profile in a pipe?\tParabolic\tFM2 PipeFlow\tFluid Mechanics Unit 2",
        "Name one cause of transition to turbulence.\tA rough pipe wall\tFM2 PipeFlow\tFluid Mechanics Unit 2"]

MARP = ["---", "marp: true", "---", "", "# Pipe flow regimes for Unit 2", "", "---", "",
        "## Laminar and turbulent flow in a circular pipe", "",
        '<a href="https://www.youtube.com/watch?v=abc"><img src="images/third-party/FM2_Video_abc_thumb.jpg" alt="Thumbnail"></a>', ""]

CASES = []  # (name, type, lines, mutate, expected_exit, expected_substring)


def case(name, kind, lines, mutate=None, exit_code=0, expect=None, sources=None):
    CASES.append((name, kind, lines, mutate, exit_code, expect, sources))


def add(lines, text, at=None):
    out = list(lines)
    out.insert(len(out) if at is None else at, text)
    return out


case("notes clean", "notes", NOTES)
case("notes en dash", "notes", NOTES, lambda l: add(l, "Values of 2000–4000 are transitional."), 1, "en dash")
case("notes bee leak", "notes", NOTES, lambda l: add(l, "Like a beehive, the flow is ordered."), 1, "another subject")
case("notes past paper", "notes", NOTES, lambda l: add(l, "This came up in the March 2024 paper."), 1, "paper date")
case("notes question number", "notes", NOTES, lambda l: add(l, "See Q11(a)."), 1, "question number")
case("notes marks", "notes", NOTES, lambda l: add(l, "Describe the profile. (4 marks)"), 1, "mark allocation")
case("notes volatile", "notes", NOTES, lambda l: add(l, "This figure is volatile."), 1, "old-standard")
case("notes traps section", "notes", NOTES, lambda l: add(l, "## Traps"), 1, "revision sheet")
case("notes preamble", "notes", NOTES, lambda l: add(l, "Why this is here: context.", 1), 1, "nothing may sit")
case("notes missing image", "notes", NOTES, lambda l: add(l, "![x](images/missing.png)"), 1, "not found")
case("notes oversized image", "notes", NOTES, lambda l: add(l, "![big](images/FM2_Big_labelled.png)"), 1, "over the")
case("notes near-square sized by height", "notes", NOTES,
     lambda l: add(l, '<img src="images/FM2_Square_labelled.png" alt="s" height="750">'), 1, "over the")
case("notes image without provenance", "notes", NOTES, lambda l: add(l, "![u](images/FM2_Unlisted_plain.png)"), 1, "no row")
case("notes third-party image", "notes", NOTES,
     lambda l: add(l, "![t](images/third-party/FM2_Video_abc_thumb.jpg)"), 1, "third-party")
case("sheet clean", "revision-notes", SHEET, sources=["notes_src.md"])
case("sheet later currency than source", "revision-notes", SHEET,
     lambda l: [x.replace("1 August 2026", "5 December 2026") for x in l], 1, "later than its source", ["notes_src.md"])
case("sheet value missing from source is flagged", "revision-notes", SHEET, None, 0, "2300 appears in none",
     ["notes_src.md"])
case("sheet trap without reason", "revision-notes", SHEET,
     lambda l: add(l, "- **Trap:** laminar is fast → **Correct:** it is slow."), 1, "trap must read")
case("sheet bad currency form", "revision-notes", SHEET,
     lambda l: [x.replace("are current at", "were checked on") for x in l], 1, "standard form")
case("recap clean", "recap", RECAP)
case("recap preamble", "recap", RECAP, lambda l: add(l, "A recap for the November sitting.", 1), 1, "coverage table")
case("recap no take away", "recap", RECAP, lambda l: [x for x in l if "Take away" not in x], 1, "Take away")
case("recap unbalanced details", "recap", RECAP, lambda l: add(l, "<details>"), 1, "<details>")
case("recap evidence appendix allowed", "recap", RECAP,
     lambda l: l + ["## Past paper evidence", "", "| Paper | Question |", "|---|---|", "| March 2024 paper | Q11(a) |"], 0, None)
case("recap evidence not last", "recap", RECAP,
     lambda l: l[:-4] + ["## Past paper evidence", "", "| x |"] + l[-4:], 1, "last section")
case("anki clean", "anki", ANKI)
case("anki list card", "anki", ANKI,
     lambda l: add(l, "List the four flow regimes.\tLaminar\tFM2 PipeFlow\tFluid Mechanics Unit 2"), 1, "more than one point")
case("anki five fields", "anki", ANKI, lambda l: add(l, "a\tb\tc\td\te"), 1, "5 fields")
case("anki duplicate", "anki", ANKI, lambda l: add(l, l[4]), 1, "duplicate front")
case("anki wrong deck", "anki", ANKI, lambda l: add(l, "Q front\tback\tFM2 X\tBBKA Module 3"), 1, "deck name")
case("anki image with html false", "anki", ANKI,
     lambda l: add(l, 'What is part B? <img src="FM2_Pipe_Profile_labelled.png">\tWall\tFM2 PipeFlow\tFluid Mechanics Unit 2'),
     1, "#html:false")
case("anki volatile tag", "anki", ANKI, lambda l: add(l, "x front?\ty\tFM2 Volatile\tFluid Mechanics Unit 2"), 1, "Volatile")
case("marp clean", "marp", MARP)
case("marp currency later than source", "marp", MARP,
     lambda l: add(l, "Time-sensitive facts in this deck are current at 5 December 2026."), 1, "later than its source", ["notes_src.md"])
case("marp currency matches source", "marp", MARP,
     lambda l: add(l, "Time-sensitive facts in this deck are current at 1 August 2026."), 0, None, ["notes_src.md"])
case("marp iframe", "marp", MARP, lambda l: add(l, '<iframe src="https://www.youtube-nocookie.com/embed/abc"></iframe>'), 1, "iframe")
case("marp local video", "marp", MARP, lambda l: add(l, '<a href="video.mp4">watch</a>'), 1, "local file")
case("marp recall label", "marp", MARP, lambda l: add(l, "Recall: the profile is parabolic."), 1, "scaffolding")
case("marp take away title", "marp", MARP, lambda l: add(l, "## Take away"), 1, "take away")


def main():
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        img = os.path.join(tmp, "images")
        os.makedirs(os.path.join(img, "third-party"))
        png(os.path.join(img, "FM2_Pipe_Profile_labelled.png"), 500, 300)
        png(os.path.join(img, "FM2_Big_labelled.png"), 1600, 900)
        png(os.path.join(img, "FM2_Square_labelled.png"), 1000, 1100)
        png(os.path.join(img, "FM2_Unlisted_plain.png"), 100, 100)
        png(os.path.join(img, "third-party", "FM2_Video_abc_thumb.jpg"), 480, 360)
        with open(os.path.join(img, "PROVENANCE.md"), "w") as fh:
            fh.write("| FM2_Pipe_Profile_labelled.png | handbook |\n| FM2_Big_labelled.png | handbook |\n"
                     "| FM2_Square_labelled.png | handbook |\n| FM2_Video_abc_thumb.jpg | YouTube |\n")
        with open(os.path.join(tmp, "notes_src.md"), "w") as fh:
            fh.write("**Currency:** Time-sensitive facts in this note are current at 1 August 2026.\n")
        profile = os.path.join(tmp, "Revision-Subject-Profile.md")
        with open(profile, "w") as fh:
            fh.write(PROFILE)
        ext = {"anki": ".tsv"}
        for n, (name, kind, lines, mutate, want, expect, sources) in enumerate(CASES):
            body = mutate(lines) if mutate else lines
            path = os.path.join(tmp, f"case{n}{ext.get(kind, '.md')}")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(body) + "\n")
            cmd = [sys.executable, "-B", CHECKER, "--type", kind, path, "--profile", profile]
            for s in sources or []:
                cmd += ["--source", os.path.join(tmp, s)]
            res = subprocess.run(cmd, capture_output=True, text=True)
            ok = res.returncode == want and (expect is None or expect in res.stdout)
            if want == 0 and res.returncode == 0:
                ok = ok and "ERROR" not in res.stdout
            print(f"{'PASS' if ok else 'FAIL'}  {name}")
            if not ok:
                failures += 1
                print("      expected exit", want, "and", repr(expect))
                print("      " + res.stdout.replace("\n", "\n      ") + res.stderr)
        # The beekeeping profile must not flag its own terms.
        bee = os.path.join(tmp, "bee_notes.md")
        with open(bee, "w") as fh:
            fh.write("\n".join(NOTES + ["Varroa mites live in the hive and the NBU tracks them."]) + "\n")
        res = subprocess.run([sys.executable, "-B", CHECKER, "--type", "notes", bee, "--profile", BEE_PROFILE],
                             capture_output=True, text=True)
        ok = res.returncode == 0 and "another subject" not in res.stdout
        print(f"{'PASS' if ok else 'FAIL'}  beekeeping profile allows its own terms")
        failures += 0 if ok else 1
    print(f"{len(CASES) + 1 - failures} passed, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

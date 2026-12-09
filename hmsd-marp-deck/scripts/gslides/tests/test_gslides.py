"""Tests for the Google Slides export. Run: python3 -I -m unittest discover -s <this folder> -v

Every check is shown to fail on a known-bad input as well as to pass on good input, and the
checker is also run against a deliberately broken copy of real converter output.
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
sys.path.insert(0, SCRIPTS)

import check_requests  # noqa: E402
import diagrams  # noqa: E402
import marp_to_slides  # noqa: E402
import notes_to_slides  # noqa: E402
from slides_lib import Batch, Page, check_profile, load_profile, plain, rich, split_batches  # noqa: E402

FIX = os.path.join(HERE, "fixtures")
DECK = os.path.join(FIX, "deck", "deck.md")
PROFILE = os.path.join(FIX, "profile.json")
DIAG = os.path.join(FIX, "deck", "diagrams")


def read(p):
    with open(p) as f:
        return f.read()


class ExportRun(unittest.TestCase):
    """Runs the converter once on the sample deck."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.out = os.path.join(cls.tmp, "out")
        rc = marp_to_slides.main([DECK, "--profile", PROFILE, "--out", cls.out])
        assert rc == 0, rc
        cls.manifest = json.loads(read(os.path.join(cls.out, "manifest.json")))
        cls.batches, cls.files = check_requests.load_batches(cls.out)
        cls.profile = load_profile(PROFILE)
        cls.reqs = [r for b in cls.batches for r in b]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def names(self):
        return [next(iter(r)) for r in self.reqs]


class TestConverterOutput(ExportRun):
    def test_produces_batches(self):
        self.assertGreater(len(self.files), 0)
        self.assertGreater(len(self.reqs), 50)

    def test_title_and_closing_skipped_by_default(self):
        skipped = {s["marp_slide"] for s in self.manifest["skipped"]}
        self.assertEqual(skipped, {1, 10})
        self.assertEqual(len(self.manifest["slides"]), 8)

    def test_slides_inserted_in_order_after_the_named_slide(self):
        positions = [s["position"] for s in self.manifest["slides"]]
        self.assertEqual(positions, list(range(4, 12)))   # insert_index 2, so the first lands at position 4

    def test_speaker_notes_not_exported(self):
        text = json.dumps(self.reqs)
        self.assertNotIn("Speaker note", text)
        self.assertIn("One record per order", text)

    def test_table_uses_carrier_and_fills_every_cell(self):
        dups = [r["duplicateObject"] for r in self.reqs if "duplicateObject" in r]
        self.assertTrue(any(d["objectId"] == "existing_table_slide" for d in dups))
        cells = {(r["insertText"]["cellLocation"]["rowIndex"], r["insertText"]["cellLocation"]["columnIndex"])
                 for r in self.reqs if "insertText" in r and "cellLocation" in r["insertText"]
                 and r["insertText"]["text"] != " "}
        self.assertEqual(len(cells), 4 * 4)

    def test_divider_copies_the_deck_divider(self):
        kinds = [s["kind"] for s in self.manifest["slides"]]
        self.assertIn("divider", kinds)
        self.assertIn("Delivery plan", json.dumps(self.reqs))

    def test_unsupported_diagram_becomes_placeholder_with_warning(self):
        warn = [w for s in self.manifest["slides"] for w in s["warnings"]]
        self.assertTrue(any("pie" in w and "placeholder" in w for w in warn))
        self.assertIn("[Insert figure: diagrams/pie.svg]", json.dumps(self.reqs))

    def test_supported_diagrams_are_drawn_natively(self):
        text = json.dumps(self.reqs)
        for label in ("Receives the change", "Authorise payment", "Example component"):
            self.assertIn(label, text)
        self.assertNotIn("[Insert figure: diagrams/flow.svg]", text)
        self.assertIn('"lineCategory": "BENT"', text)

    def test_checker_passes_real_output(self):
        self.assertEqual(check_requests.check(self.batches, self.profile), [])


class TestTitleAndClosing(unittest.TestCase):
    def run_export(self, *flags):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "out")
            self.assertEqual(marp_to_slides.main([DECK, "--profile", PROFILE, "--out", out, *flags]), 0)
            batches, _ = check_requests.load_batches(out)
            return json.loads(read(os.path.join(out, "manifest.json"))), [r for b in batches for r in b]

    def test_include_title_takes_the_title_slide_only(self):
        m, reqs = self.run_export("--include-title")
        kinds = [s["kind"] for s in m["slides"]]
        self.assertIn("title", kinds)
        self.assertNotIn("closing", kinds)
        self.assertEqual([s["marp_slide"] for s in m["skipped"]], [10])

    def test_include_closing_takes_the_closing_slide_only(self):
        m, _ = self.run_export("--include-closing")
        kinds = [s["kind"] for s in m["slides"]]
        self.assertIn("closing", kinds)
        self.assertNotIn("title", kinds)

    def test_title_slide_copies_the_divider(self):
        m, reqs = self.run_export("--include-title")
        sid = next(s["slide_id"] for s in m["slides"] if s["kind"] == "title")
        dup = [r["duplicateObject"] for r in reqs if "duplicateObject" in r and
               r["duplicateObject"]["objectIds"].get(r["duplicateObject"]["objectId"]) == sid]
        self.assertEqual(dup[0]["objectId"], "existing_divider")


class TestNotes(ExportRun):
    """The notes step clears inherited notes on every slide and adds only the notes asked for."""

    def ids(self):
        return {s["slide_id"]: s["slide_id"] + "_notes" for s in self.manifest["slides"]}

    def notes_run(self, *extra):
        d = tempfile.mkdtemp(dir=self.tmp)
        idf = os.path.join(d, "ids.json")
        with open(idf, "w") as f:
            json.dump(self.ids(), f)
        out = os.path.join(d, "notes")
        rc = notes_to_slides.main([DECK, "--manifest", os.path.join(self.out, "manifest.json"),
                                   "--notes-ids", idf, "--out", out, *extra])
        self.assertEqual(rc, 0)
        batches, _ = check_requests.load_batches(out)
        return batches, idf

    def test_directives_are_not_notes(self):
        slides = marp_to_slides.split_slides(read(DECK))
        self.assertEqual(notes_to_slides.notes_of(slides[0]), "")
        self.assertIn("must not be exported", notes_to_slides.notes_of(slides[1]))

    def test_internal_note_is_flagged_and_plain_note_is_not(self):
        slides = marp_to_slides.split_slides(read(DECK))
        self.assertTrue(notes_to_slides.flags(notes_to_slides.notes_of(slides[2])))
        self.assertEqual(notes_to_slides.flags(notes_to_slides.notes_of(slides[3])), [])

    def test_notes_that_forbid_sharing_are_flagged(self):
        for text in ("Speaker note that must not be exported.", "Do not share this with the client.",
                     "Not to be shown outside the team."):
            self.assertTrue(notes_to_slides.flags(text), text)

    def test_default_run_clears_every_slide_and_adds_nothing(self):
        batches, _ = self.notes_run()
        reqs = [r for b in batches for r in b]
        cleared = {r["deleteText"]["objectId"] for r in reqs if "deleteText" in r}
        self.assertEqual(cleared, set(self.ids().values()))
        added = [r for r in reqs if "insertText" in r and r["insertText"]["text"] != " "]
        self.assertEqual(added, [])

    def test_include_adds_only_the_named_slides(self):
        batches, _ = self.notes_run("--include", "4")
        text = json.dumps(batches)
        self.assertIn("pause for questions", text)
        self.assertNotIn("rate card", text)
        self.assertNotIn("must not be exported", text)

    def test_checker_accepts_notes_batch_only_with_the_notes_ids(self):
        batches, idf = self.notes_run("--include", "all")
        ids = list(self.ids().values())
        self.assertEqual(check_requests.check(batches, self.profile, ids), [])
        probs = check_requests.check(batches, self.profile)
        self.assertTrue(any("did not create" in p for p in probs), probs)

    def test_checker_catches_clearing_notes_without_a_space_first(self):
        batches, _ = self.notes_run()
        broken = [[r for r in batches[0] if not ("insertText" in r and r["insertText"]["text"] == " ")]]
        probs = check_requests.check(broken, self.profile, list(self.ids().values()))
        self.assertTrue(any("notes box" in p for p in probs), probs)

    def test_missing_notes_id_is_refused(self):
        d = tempfile.mkdtemp(dir=self.tmp)
        idf = os.path.join(d, "ids.json")
        with open(idf, "w") as f:
            json.dump({}, f)
        rc = notes_to_slides.main([DECK, "--manifest", os.path.join(self.out, "manifest.json"),
                                   "--notes-ids", idf, "--out", d])
        self.assertEqual(rc, 2)


class TestTableHeaderColour(unittest.TestCase):
    def export(self, header_colour):
        prof = json.loads(read(PROFILE))
        if header_colour:
            prof["model_slide"]["header_text_colour"] = header_colour
        with tempfile.TemporaryDirectory() as d:
            pp = os.path.join(d, "p.json")
            with open(pp, "w") as f:
                json.dump(prof, f)
            out = os.path.join(d, "out")
            self.assertEqual(marp_to_slides.main([DECK, "--profile", pp, "--out", out, "--slides", "3"]), 0)
            batches, _ = check_requests.load_batches(out)
        return [r for b in batches for r in b]

    def header_styles(self, reqs):
        return [r["updateTextStyle"] for r in reqs if "updateTextStyle" in r
                and r["updateTextStyle"].get("cellLocation", {}).get("rowIndex") == 0
                and "foregroundColor" in r["updateTextStyle"]["style"]]

    def test_header_text_colour_applied_when_the_profile_names_it(self):
        styles = self.header_styles(self.export("LIGHT1"))
        self.assertEqual(len(styles), 4)
        self.assertTrue(all(s["style"]["foregroundColor"]["opaqueColor"] == {"themeColor": "LIGHT1"} for s in styles))

    def test_header_text_left_to_the_deck_otherwise(self):
        self.assertEqual(self.header_styles(self.export(None)), [])


class TestTitleWrapWarning(unittest.TestCase):
    def test_a_title_that_wraps_is_reported_even_when_its_box_fits_two_lines(self):
        prof = json.loads(read(PROFILE))
        x, y, w, h = prof["title_box_emu"]
        prof["title_box_emu"] = [x, y, w, h * 3]          # room for several lines
        long_deck = read(DECK).replace("# The booking platform keeps every change to an order traceable",
                                       "# " + "The booking platform keeps every single change to an order fully traceable " * 2)
        with tempfile.TemporaryDirectory() as d:
            dp, pp = os.path.join(d, "deck.md"), os.path.join(d, "p.json")
            with open(dp, "w") as f:
                f.write(long_deck)
            with open(pp, "w") as f:
                json.dump(prof, f)
            shutil.copytree(DIAG, os.path.join(d, "diagrams"))
            out = os.path.join(d, "out")
            self.assertEqual(marp_to_slides.main([dp, "--profile", pp, "--out", out, "--slides", "2-3"]), 0)
            m = json.loads(read(os.path.join(out, "manifest.json")))
        self.assertTrue(any("second line" in w for w in m["slides"][0]["warnings"]), m["slides"][0]["warnings"])
        self.assertFalse(any("second line" in w for w in m["slides"][1]["warnings"]))


class TestSlidePositions(unittest.TestCase):
    """Simulate Slides' move rule (the target index counts the moved slide in its old place)
    and confirm every exported slide lands, in order, straight after the named slide."""

    def simulate(self, profile_changes):
        prof = json.loads(read(PROFILE))
        prof.update(profile_changes)
        with tempfile.TemporaryDirectory() as d:
            pp = os.path.join(d, "p.json")
            with open(pp, "w") as f:
                json.dump(prof, f)
            out = os.path.join(d, "out")
            self.assertEqual(marp_to_slides.main([DECK, "--profile", pp, "--out", out]), 0)
            batches, _ = check_requests.load_batches(out)
            manifest = json.loads(read(os.path.join(out, "manifest.json")))
        n_existing = 12
        deck = [f"old{i}" for i in range(n_existing)]
        idx = {"existing_table_slide": prof["model_slide"]["index"], "existing_divider": prof["divider"]["index"]}
        for i, k in idx.items():
            deck[k] = i
        anchor = deck[prof["insert_index"]]
        for r in (r for b in batches for r in b):
            (name, body), = r.items()
            if name == "createSlide":
                deck.insert(body["insertionIndex"], body["objectId"])
            elif name == "duplicateObject" and body["objectId"] in deck:
                src = body["objectId"]
                deck.insert(deck.index(src) + 1, body["objectIds"][src])
            elif name == "updateSlidesPosition":
                sid = body["slideObjectIds"][0]
                target = body["insertionIndex"]
                old = deck.index(sid)
                deck.pop(old)
                deck.insert(target - 1 if old < target else target, sid)
        new = [s["slide_id"] for s in manifest["slides"]]
        start = deck.index(anchor) + 1
        self.assertEqual(deck[start:start + len(new)], new)

    def test_sources_before_the_insertion_point(self):
        p = json.loads(read(PROFILE))
        ms = dict(p.get("model_slide") or p["table_carrier"], index=1)
        self.simulate({"insert_index": 6, "model_slide": ms, "divider": dict(p["divider"], index=2)})

    def test_sources_after_the_insertion_point(self):
        p = json.loads(read(PROFILE))
        ms = dict(p.get("model_slide") or p["table_carrier"], index=9)
        self.simulate({"insert_index": 3, "model_slide": ms, "divider": dict(p["divider"], index=10)})


class TestCheckerCatchesBrokenRealOutput(ExportRun):
    """Break copies of real converter output and confirm the checker reports each break."""

    def broken(self, mutate):
        b = copy.deepcopy(self.batches)
        mutate(b)
        return check_requests.check(b, self.profile)

    def test_delete_of_an_existing_slide(self):
        probs = self.broken(lambda b: b[-1].append({"deleteObject": {"objectId": "existing_slide_1"}}))
        self.assertTrue(any("did not create" in p for p in probs), probs)

    def test_edit_of_an_existing_object(self):
        probs = self.broken(lambda b: b[0].append({"insertText": {"objectId": "existing_title", "text": "x"}}))
        self.assertTrue(any("did not create" in p for p in probs), probs)

    def test_duplicate_id(self):
        def m(b):
            first = next(r for r in b[0] if "createShape" in r)
            b[-1].append(copy.deepcopy(first))
        probs = self.broken(m)
        self.assertTrue(any("created twice" in p for p in probs), probs)

    def test_short_id(self):
        def m(b):
            r = next(r for r in b[0] if "createShape" in r)
            r["createShape"]["objectId"] = "mx_a"
        probs = self.broken(m)
        self.assertTrue(any("5 to 50" in p for p in probs), probs)

    def test_wrong_prefix(self):
        def m(b):
            r = next(r for r in b[0] if "createShape" in r)
            r["createShape"]["objectId"] = "other_shape_1"
        probs = self.broken(m)
        self.assertTrue(any("prefix" in p for p in probs), probs)

    def test_off_page_shape(self):
        def m(b):
            r = next(r for r in b[0] if "createShape" in r)
            r["createShape"]["elementProperties"]["transform"]["translateX"] = 20_000_000
        probs = self.broken(m)
        self.assertTrue(any("off the page" in p for p in probs), probs)

    def test_tiny_font(self):
        def m(b):
            r = next(r for r in b[0] if "updateTextStyle" in r and "fontSize" in r["updateTextStyle"]["style"])
            r["updateTextStyle"]["style"]["fontSize"]["magnitude"] = 4
        probs = self.broken(m)
        self.assertTrue(any("below the minimum" in p for p in probs), probs)

    def test_clearing_an_empty_cell(self):
        def m(b):
            for bb in b:
                for i, r in enumerate(bb):
                    if "insertText" in r and r["insertText"].get("text") == " " and "cellLocation" in r["insertText"]:
                        del bb[i]
                        return
        probs = self.broken(m)
        self.assertTrue(any("empty cell" in p for p in probs), probs)

    def test_empty_insert_text(self):
        def m(b):
            r = next(r for r in b[0] if "insertText" in r and "cellLocation" not in r["insertText"])
            r["insertText"]["text"] = ""
        probs = self.broken(m)
        self.assertTrue(any("empty text" in p for p in probs), probs)

    def test_copying_an_unlisted_slide(self):
        probs = self.broken(lambda b: b[0].insert(0, {"duplicateObject": {"objectId": "some_other_slide",
                                                                          "objectIds": {"some_other_slide": "mx_zz99"}}}))
        self.assertTrue(any("neither created" in p for p in probs), probs)

    def test_oversized_batch(self):
        probs = check_requests.check([[{"deleteObject": {"objectId": "nothing1"}}] * 400], self.profile)
        self.assertTrue(any("more than the limit" in p for p in probs), probs)

    def test_no_requests_at_all(self):
        probs = check_requests.check([], self.profile)
        self.assertTrue(any("produced nothing" in p for p in probs), probs)


class TestCheckerCli(unittest.TestCase):
    def test_cli_fails_on_empty_folder(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "check_requests.py"), d,
                                "--profile", PROFILE], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("no batch", r.stdout)


class TestProfile(unittest.TestCase):
    def test_fixture_profile_is_valid(self):
        self.assertEqual(check_profile(json.loads(read(PROFILE))), [])

    def test_missing_field_reported(self):
        p = json.loads(read(PROFILE))
        del p["content_box_emu"]
        self.assertIn("missing content_box_emu", check_profile(p))

    def test_box_outside_page_reported(self):
        p = json.loads(read(PROFILE))
        p["content_box_emu"] = [0, 0, 99_000_000, 100]
        self.assertTrue(any("outside the page" in x for x in check_profile(p)))

    def test_bad_colour_reported(self):
        p = json.loads(read(PROFILE))
        p["colours"]["note_fill"] = "green"
        self.assertTrue(any("note_fill" in x for x in check_profile(p)))

    def test_layout_id_optional_with_a_model_slide(self):
        p = json.loads(read(PROFILE))
        p.pop("content_layout_id", None)
        self.assertEqual(check_profile(p), [])
        p.pop("model_slide")
        self.assertTrue(any("content_layout_id" in x for x in check_profile(p)))

    def test_bad_prefix_reported(self):
        p = json.loads(read(PROFILE))
        p["id_prefix"] = "x"
        self.assertTrue(any("id_prefix" in x for x in check_profile(p)))


class TestParsing(unittest.TestCase):
    def setUp(self):
        self.slides = marp_to_slides.split_slides(read(DECK))

    def test_slide_count_and_classes(self):
        self.assertEqual(len(self.slides), 10)
        self.assertEqual(marp_to_slides.slide_class(self.slides[0]), ["title"])

    def test_text_slide_blocks(self):
        cls, title, blocks = marp_to_slides.parse_slide(self.slides[1])
        self.assertEqual([b["t"] for b in blocks], ["lead", "bullets", "note"])
        self.assertEqual([lvl for lvl, _ in blocks[1]["items"]], [0, 0, 1, 0])

    def test_columns_hold_figure_and_bullets(self):
        _, _, blocks = marp_to_slides.parse_slide(self.slides[3])
        self.assertEqual(blocks[0]["t"], "cols")
        self.assertEqual([[b["t"] for b in c] for c in blocks[0]["cols"]], [["fig"], ["bullets"]])

    def test_page_offset_shifts_references(self):
        self.assertIn("page 11", marp_to_slides.inline("see page 3", 8))
        self.assertEqual(marp_to_slides.inline("see page 3", 0), "see page 3")


class TestDiagrams(unittest.TestCase):
    def test_flowchart_nodes_shapes_and_edges(self):
        prims, W, H, notes = diagrams.flowchart(read(os.path.join(DIAG, "flow.mmd")), read(os.path.join(DIAG, "flow.svg")))
        boxes = {p["id"]: p for p in prims if p["k"] == "box"}
        self.assertEqual(set(boxes), {"api", "rules", "store", "reject"})
        self.assertEqual(boxes["rules"]["shape"], "DIAMOND")
        self.assertEqual(boxes["store"]["shape"], "CAN")
        self.assertEqual(boxes["api"]["role"], "entry")
        edges = [(p["src"], p["tgt"], p["dash"]) for p in prims if p["k"] == "edge"]
        self.assertEqual(sorted(edges), [("api", "rules", "SOLID"), ("rules", "reject", "DOT"), ("rules", "store", "SOLID")])
        self.assertEqual(plain(boxes["api"]["text"]), "API\nReceives the change")

    def test_flowchart_svg_without_nodes_is_rejected(self):
        svg = read(os.path.join(DIAG, "flow.svg")).replace('class="node ', 'class="nod ')
        with self.assertRaises(diagrams.Unsupported):
            diagrams.flowchart(read(os.path.join(DIAG, "flow.mmd")), svg)

    def test_sequence_counts(self):
        prims, W, H, _ = diagrams.sequence(read(os.path.join(DIAG, "seq.mmd")))
        heads = [p for p in prims if p["k"] == "box" and p.get("id", "").startswith("p_")]
        self.assertEqual(len(heads), 2)
        labels = [plain(p["text"]) for p in prims if p["k"] == "label"]
        self.assertIn("1. Authorise payment", labels)
        self.assertIn("4. Capture payment", labels)

    def test_sequence_without_messages_is_rejected(self):
        with self.assertRaises(diagrams.Unsupported):
            diagrams.sequence("sequenceDiagram\n    participant A\n")

    def test_print_svg(self):
        prims, W, H, _ = diagrams.print_svg(read(os.path.join(DIAG, "arch.svg")))
        roles = sorted(p.get("role") or "" for p in prims if p["k"] in ("box", "zone"))
        self.assertIn("zone", roles)
        self.assertEqual(roles.count("ext"), 2)

    def test_other_svg_is_rejected(self):
        with self.assertRaises(diagrams.Unsupported):
            diagrams.print_svg(read(os.path.join(DIAG, "pie.svg")))

    def test_kind_of(self):
        self.assertEqual(diagrams.kind_of(read(os.path.join(DIAG, "pie.mmd"))), "pie")
        self.assertEqual(diagrams.kind_of("%% note\nflowchart TB\n a-->b"), "flowchart")


class TestLib(unittest.TestCase):
    def test_overflowing_text_gets_an_overlay_and_a_warning_when_it_cannot_fit(self):
        prof = load_profile(PROFILE)
        b = Batch("mx")
        pg = Page(b, "mx_page1", prof)
        _, top = pg.shape("RECTANGLE", 0, 0, 40, 20, paras=rich("Extraordinarily long label text here"), size=9, min_size=7)
        self.assertTrue(top.startswith("mx_gp"))
        self.assertTrue(pg.warnings)
        pg2 = Page(Batch("mx"), "mx_page1", prof)
        _, top2 = pg2.shape("RECTANGLE", 0, 0, 200, 40, paras=rich("Short"), size=9)
        self.assertTrue(top2.startswith("mx_sh"))
        self.assertEqual(pg2.warnings, [])

    def test_unattached_diagonal_line_refused(self):
        pg = Page(Batch("mx"), "mx_page1", load_profile(PROFILE))
        with self.assertRaises(ValueError):
            pg.line(0, 0, 10, 10)

    def test_split_batches_keeps_order_and_breaks_only_before_creates(self):
        reqs = [{"createShape": {"objectId": f"mx_s{i}"}} if i % 3 == 0 else {"insertText": {"objectId": "x", "text": "a"}}
                for i in range(30)]
        chunks = split_batches(reqs, 5)
        self.assertEqual([r for c in chunks for r in c], reqs)
        self.assertTrue(all("createShape" in c[0] for c in chunks[1:]))
        self.assertGreater(len(chunks), 1)


if __name__ == "__main__":
    unittest.main()

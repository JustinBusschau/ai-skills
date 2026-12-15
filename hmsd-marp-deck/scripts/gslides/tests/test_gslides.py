"""Tests for the Google Slides export. Run: python3 -I -B -m unittest discover -s <this folder> -v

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
try:
    import check_deck  # noqa: E402
except ImportError:          # reported by the tests that use it
    check_deck = None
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
        self.assertEqual(check_requests.check(batches, self.profile, self.ids(), earlier=[self.manifest]), [])
        probs = check_requests.check(batches, self.profile)
        self.assertTrue(any("did not create" in p for p in probs), probs)

    def test_two_slides_sharing_a_notes_id_is_refused(self):
        batches, _ = self.notes_run()
        ids = dict(self.ids())
        a, b = list(ids)[:2]
        ids[b] = ids[a]
        probs = check_requests.check(batches, self.profile, ids, earlier=[self.manifest])
        self.assertTrue(any("share one notes ID" in p for p in probs), probs)

    def test_notes_box_of_a_slide_the_export_did_not_create_is_refused(self):
        batches, _ = self.notes_run()
        ids = dict(self.ids())
        first = next(iter(ids))
        ids["existing_table_slide"] = ids.pop(first)
        probs = check_requests.check(batches, self.profile, ids, earlier=[self.manifest])
        self.assertTrue(any("existing_table_slide" in p for p in probs), probs)

    def test_checker_catches_clearing_notes_without_a_space_first(self):
        batches, _ = self.notes_run()
        broken = [[r for r in batches[0] if not ("insertText" in r and r["insertText"]["text"] == " ")]]
        probs = check_requests.check(broken, self.profile, self.ids(), earlier=[self.manifest])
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
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(SCRIPTS, "check_requests.py"), d,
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

    def test_page_references_are_listed_with_context(self):
        slides = ["# A\n\nSee page 12 of the tender.\n<!-- page 99 in a note -->", "# B\n\nCovered on pages 3 to 4."]
        refs = marp_to_slides.page_refs(slides)
        self.assertEqual([(r["n"], r["slide"], r["ref"]) for r in refs],
                         [(1, 1, "page 12"), (2, 2, "pages 3 to 4")])
        self.assertIn("of the tender", refs[0]["context"])

    def test_only_chosen_page_references_are_shifted(self):
        slides = ["# A\n\nSee page 12 of the tender.", "# B\n\nCovered on pages 3 to 4.\n<!-- page 3 -->"]
        out = marp_to_slides.shift_page_refs(slides, lambda k: k + 8, {2})
        self.assertIn("page 12 of the tender", out[0])
        self.assertIn("pages 11 to 12", out[1])
        self.assertIn("<!-- page 3 -->", out[1])
        self.assertEqual(marp_to_slides.shift_page_refs(slides, lambda k: k + 8, "all")[0],
                         "# A\n\nSee page 20 of the tender.")

    def test_chosen_reference_is_renumbered_to_where_its_slide_lands(self):
        # the fixture's only reference is 'page 3' on slide 2; with insert_index 2 and the title
        # slide skipped, Marp slide 3 lands at position 5 of the Google deck
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(marp_to_slides.main([DECK, "--profile", PROFILE, "--out", d, "--page-refs", "1"]), 0)
            batches, _ = check_requests.load_batches(d)
        text = json.dumps(batches)
        self.assertIn("see page 5", text)
        self.assertNotIn("see page 3", text)

    def test_reference_to_a_slide_not_exported_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            rc = marp_to_slides.main([DECK, "--profile", PROFILE, "--out", d, "--page-refs", "1", "--slides", "2"])
        self.assertEqual(rc, 2)

    def test_reference_number_out_of_range_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            rc = marp_to_slides.main([DECK, "--profile", PROFILE, "--out", d, "--page-refs", "7"])
        self.assertEqual(rc, 2)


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


class TestCheckerRefusesUnknownAndDeckWideRequests(ExportRun):
    """The checker accepts only request types it knows how to check, so nothing reaches an existing slide."""

    def with_extra(self, req, **kw):
        b = copy.deepcopy(self.batches)
        b[-1].append(req)
        return check_requests.check(b, self.profile, **kw)

    def test_unknown_request_types_are_refused(self):
        for req in ({"updatePageProperties": {"objectId": "existing_slide_1", "pageProperties": {}, "fields": "*"}},
                    {"updateSlideProperties": {"objectId": "existing_slide_1", "slideProperties": {}, "fields": "*"}},
                    {"ungroupObjects": {"objectIds": ["existing_group"]}},
                    {"deleteParagraphBullets": {"objectId": "existing_title", "textRange": {"type": "ALL"}}},
                    {"replaceAllShapesWithImage": {"imageUrl": "https://example.com/x.png",
                                                   "containsText": {"text": "Logo"}}}):
            probs = self.with_extra(req)
            self.assertTrue(any("not a request type" in p for p in probs), (req, probs))

    def test_replace_all_text_must_be_limited_to_created_slides(self):
        deck_wide = {"replaceAllText": {"containsText": {"text": "x"}, "replaceText": "y"}}
        self.assertTrue(any("pageObjectIds" in p for p in self.with_extra(deck_wide)))
        other = {"replaceAllText": {"containsText": {"text": "x"}, "replaceText": "y",
                                    "pageObjectIds": ["existing_slide_1"]}}
        self.assertTrue(any("did not create" in p for p in self.with_extra(other)))
        own = {"replaceAllText": {"containsText": {"text": "x"}, "replaceText": "y",
                                  "pageObjectIds": [self.manifest["slides"][0]["slide_id"]]}}
        self.assertEqual(self.with_extra(own), [])

    def test_body_text_below_the_body_minimum_is_refused(self):
        tid = next(r["createShape"]["objectId"] for r in self.reqs
                   if "createShape" in r and r["createShape"]["shapeType"] == "TEXT_BOX"
                   and self.manifest["text_kinds"].get(r["createShape"]["objectId"]) == "body")
        small = {"updateTextStyle": {"objectId": tid, "textRange": {"type": "ALL"},
                                     "style": {"fontSize": {"magnitude": 7.5, "unit": "PT"}}, "fields": "fontSize"}}
        probs = self.with_extra(small, text_kinds=self.manifest["text_kinds"])
        self.assertTrue(any("below the minimum 9" in p for p in probs), probs)
        self.assertEqual(check_requests.check(self.batches, self.profile, text_kinds=self.manifest["text_kinds"]), [])


class TestFollowUpBatches(ExportRun):
    """Fixes after the visual check, and deletes before a re-export, go through the checker too."""

    def run_cli(self, folder, *extra):
        return subprocess.run([sys.executable, "-I", "-B", os.path.join(SCRIPTS, "check_requests.py"), folder,
                               "--profile", PROFILE, *extra], capture_output=True, text=True)

    def write(self, reqs):
        d = tempfile.mkdtemp(dir=self.tmp)
        with open(os.path.join(d, "batch-01.json"), "w") as f:
            json.dump(reqs, f)
        return d

    def test_fix_batch_on_earlier_slides_needs_their_manifest(self):
        sid = self.manifest["slides"][0]["slide_id"]
        shape = next(i for i in self.manifest["created_ids"] if "_tx" in i)
        d = self.write([{"updatePageElementTransform": {"objectId": shape, "applyMode": "RELATIVE",
                                                        "transform": {"scaleX": 1, "scaleY": 1, "translateX": 0,
                                                                      "translateY": 12700, "unit": "EMU"}}},
                        {"replaceAllText": {"containsText": {"text": "x"}, "replaceText": "y", "pageObjectIds": [sid]}}])
        self.assertEqual(self.run_cli(d).returncode, 1)
        r = self.run_cli(d, "--created-by", os.path.join(self.out, "manifest.json"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_deleting_earlier_slides_allows_only_those_slides(self):
        man = os.path.join(self.out, "manifest.json")
        ok = self.write([{"deleteObject": {"objectId": s["slide_id"]}} for s in self.manifest["slides"]])
        self.assertEqual(self.run_cli(ok, "--created-by", man).returncode, 0)
        bad = self.write([{"deleteObject": {"objectId": "existing_slide_1"}}])
        r = self.run_cli(bad, "--created-by", man)
        self.assertEqual(r.returncode, 1)
        self.assertIn("did not create", r.stdout)


class TestDeckStateCheck(ExportRun):
    """check_deck.py compares the live slide order with the profile before sending and between batches."""

    def deck(self):
        d = [f"old{i}" for i in range(12)]
        d[2] = self.profile["insert_after_slide_id"]
        d[self.profile["model_slide"]["index"]] = self.profile["model_slide"]["slide_id"]
        d[self.profile["divider"]["index"]] = self.profile["divider"]["slide_id"]
        return d

    def test_matching_deck_passes_before_sending(self):
        self.assertEqual(check_deck.check(self.deck(), self.profile), [])

    def test_slide_added_above_the_insertion_point_is_caught(self):
        d = self.deck()
        d.insert(0, "colleague_new_slide")
        probs = check_deck.check(d, self.profile)
        self.assertTrue(any("insert_index" in p for p in probs), probs)

    def test_between_batches_only_this_exports_slides_may_appear(self):
        base = self.deck()
        new = [s["slide_id"] for s in self.manifest["slides"]]
        now = base[:3] + new[:3] + base[3:]
        self.assertEqual(check_deck.check(now, self.profile, baseline=base, manifest=self.manifest), [])
        moved = list(now)
        moved.insert(0, moved.pop(5))
        self.assertTrue(check_deck.check(moved, self.profile, baseline=base, manifest=self.manifest))
        other = now + ["someone_else"]
        probs = check_deck.check(other, self.profile, baseline=base, manifest=self.manifest)
        self.assertTrue(any("changed" in p for p in probs), probs)


class TestDeckStateCli(unittest.TestCase):
    def run_cli(self, data):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "deck.json")
            with open(f, "w") as fh:
                json.dump(data, fh)
            return subprocess.run([sys.executable, "-I", "-B", os.path.join(SCRIPTS, "check_deck.py"), f,
                                   "--profile", PROFILE], capture_output=True, text=True)

    def deck(self):
        p = json.loads(read(PROFILE))
        ids = [f"old{i}" for i in range(6)]
        ids[p["insert_index"]] = p["insert_after_slide_id"]
        ids[p["model_slide"]["index"]] = p["model_slide"]["slide_id"]
        ids[p["divider"]["index"]] = p["divider"]["slide_id"]
        return [{"objectId": i} for i in ids]

    def test_prints_the_revision_to_guard_the_next_batch(self):
        r = self.run_cli({"revisionId": "rev123", "slides": self.deck()})
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("rev123", r.stdout)

    def test_a_reply_without_a_revision_fails(self):
        self.assertEqual(self.run_cli({"slides": self.deck()}).returncode, 1)

    def test_a_moved_anchor_fails(self):
        d = self.deck()
        d.insert(0, {"objectId": "new_cover"})
        r = self.run_cli({"revisionId": "rev123", "slides": d})
        self.assertEqual(r.returncode, 1)
        self.assertIn("insert_index", r.stdout)


class TestInsertIndexRequired(unittest.TestCase):
    def test_missing_insert_index_is_reported(self):
        p = json.loads(read(PROFILE))
        p.pop("insert_index")
        self.assertIn("missing insert_index", check_profile(p))


class TestLargeTables(unittest.TestCase):
    def test_large_tables_split_into_batches_the_checker_accepts(self):
        rows = ["| A | B | C | D | E | F |", "|---|---|---|---|---|---|"] + \
               ["| **x%d** | b | c | d | e | f |" % i for i in range(24)]
        table = "\n".join(rows)
        md = f"---\nmarp: true\n---\n\n# Big table one\n\n{table}\n\n---\n\n# Big table two\n\n{table}\n"
        with tempfile.TemporaryDirectory() as d:
            dp = os.path.join(d, "deck.md")
            with open(dp, "w") as f:
                f.write(md)
            out = os.path.join(d, "out")
            self.assertEqual(marp_to_slides.main([dp, "--profile", PROFILE, "--out", out]), 0)
            batches, _ = check_requests.load_batches(out)
        limit = load_profile(PROFILE)["max_requests_per_batch"]
        self.assertGreater(len(batches), 2)
        self.assertTrue(all(len(b) <= limit for b in batches), [len(b) for b in batches])
        self.assertEqual(check_requests.check(batches, load_profile(PROFILE)), [])

    def test_split_keeps_a_slide_copy_with_its_move(self):
        reqs = [{"insertText": {"objectId": "x", "text": "a"}}] * 19 + \
               [{"duplicateObject": {"objectId": "src"}}, {"updateSlidesPosition": {"slideObjectIds": ["s"]}}] + \
               [{"insertText": {"objectId": "x", "text": "a"}}] * 5
        chunks = split_batches(reqs, 20)
        self.assertEqual([r for c in chunks for r in c], reqs)
        for c in chunks:
            if "duplicateObject" in c[-1]:
                self.fail("a batch ends between a slide copy and its move")

    def test_split_batches_never_exceeds_the_limit(self):
        reqs = [{"createShape": {"objectId": "mx_s0"}}] + [{"insertText": {"objectId": "x", "text": "a"}}] * 50
        chunks = split_batches(reqs, 20)
        self.assertEqual([r for c in chunks for r in c], reqs)
        self.assertTrue(all(len(c) <= 20 for c in chunks))


class TestDroppedFormattingWarning(unittest.TestCase):
    def test_links_and_italics_dropped_are_reported(self):
        md = "---\nmarp: true\n---\n\n# Sources\n\n- [ONS release](https://example.org/ons) is *provisional*\n"
        with tempfile.TemporaryDirectory() as d:
            dp = os.path.join(d, "deck.md")
            with open(dp, "w") as f:
                f.write(md)
            out = os.path.join(d, "out")
            self.assertEqual(marp_to_slides.main([dp, "--profile", PROFILE, "--out", out]), 0)
            warns = json.loads(read(os.path.join(out, "manifest.json")))["slides"][0]["warnings"]
        self.assertTrue(any("https://example.org/ons" in w for w in warns), warns)
        self.assertTrue(any("italic" in w for w in warns), warns)


def export_md(md, *flags):
    """Export a deck written in the test, check it with its own manifest, and return
    (manifest, all requests, checker problems)."""
    with tempfile.TemporaryDirectory() as d:
        dp = os.path.join(d, "deck.md")
        with open(dp, "w") as f:
            f.write(md)
        out = os.path.join(d, "out")
        assert marp_to_slides.main([dp, "--profile", PROFILE, "--out", out, *flags]) == 0
        man = json.loads(read(os.path.join(out, "manifest.json")))
        batches, _ = check_requests.load_batches(out)
        r = subprocess.run([sys.executable, "-I", "-B", os.path.join(SCRIPTS, "check_requests.py"), out,
                            "--profile", PROFILE], capture_output=True, text=True)
    return man, [q for b in batches for q in b], r


class TestAngleBracketsInText(unittest.TestCase):
    def test_comparisons_survive(self):
        self.assertEqual(marp_to_slides.inline("Latency stays <200 ms while load is >5x normal"),
                         "Latency stays <200 ms while load is >5x normal")
        self.assertEqual(marp_to_slides.inline("a <b>bold</b> <span class=\"x\">word</span>"), "a **bold** word")

    def test_comparisons_survive_in_table_cells(self):
        md = "---\nmarp: true\n---\n\n# Limits\n\n| Metric | Target |\n|---|---|\n| p95 | <200 ms and >99% |\n"
        _, reqs, _ = export_md(md)
        self.assertIn("<200 ms and >99%", json.dumps(reqs))

    def test_autolink_keeps_its_address_and_warns(self):
        self.assertEqual(marp_to_slides.inline("See <https://example.org/report> for detail"),
                         "See https://example.org/report for detail")
        self.assertTrue(marp_to_slides.dropped_formatting("See <https://example.org/report>"))


class TestOtherMarkdownFormatting(unittest.TestCase):
    def test_underscore_emphasis_and_strikethrough(self):
        self.assertEqual(marp_to_slides.inline("an _italic_ and __bold__ and ~~gone~~ word, id_prefix kept"),
                         "an italic and **bold** and gone word, id_prefix kept")
        w = " ".join(marp_to_slides.dropped_formatting("an _italic_ and ~~gone~~ word"))
        self.assertIn("italic", w)
        self.assertIn("strikethrough", w)
        self.assertEqual(marp_to_slides.dropped_formatting("set id_prefix and __bold__"), [])


class TestSmallTextAgreesWithChecker(unittest.TestCase):
    def test_scaled_small_text_passes_the_checker(self):
        items = "\n".join(f"- Point {i} with enough words to wrap onto a second line in a narrow column of text"
                          for i in range(34))
        md = f"---\nmarp: true\n---\n\n# Dense small text\n\n<div class=\"t-sm\">\n\n{items}\n\n</div>\n"
        man, reqs, r = export_md(md)
        sizes = [q["updateTextStyle"]["style"]["fontSize"]["magnitude"] for q in reqs
                 if "updateTextStyle" in q and "fontSize" in q["updateTextStyle"]["style"]]
        self.assertTrue(any(8 <= x < 9 for x in sizes), sizes)      # the case that used to be refused
        self.assertEqual(r.returncode, 0, r.stdout)


class TestTransformChecks(ExportRun):
    def moved(self, transform):
        tid = next(i for i in self.manifest["created_ids"] if "_tx" in i)
        b = copy.deepcopy(self.batches)
        b[-1].append({"updatePageElementTransform": {"objectId": tid, **transform}})
        return check_requests.check(b, self.profile)

    def test_moves_off_the_page_are_refused(self):
        for t in ({"applyMode": "ABSOLUTE", "transform": {"scaleX": 1, "scaleY": 1, "translateX": -5_000_000,
                                                          "translateY": 0, "unit": "EMU"}},
                  {"applyMode": "RELATIVE", "transform": {"scaleX": 1, "scaleY": 1, "translateX": 9_000_000,
                                                          "translateY": 0, "unit": "EMU"}},
                  {"applyMode": "ABSOLUTE", "transform": {"scaleX": 40, "scaleY": 1, "translateX": 0,
                                                          "translateY": 0, "unit": "EMU"}}):
            self.assertTrue(any("off the page" in p or "scale" in p for p in self.moved(t)), t)

    def test_a_large_relative_move_of_a_copied_object_is_refused(self):
        tb = next(r["duplicateObject"]["objectIds"] for r in self.reqs if "duplicateObject" in r
                  and "_tb" in next(iter(r["duplicateObject"]["objectIds"].values())))
        oid = next(iter(tb.values()))
        b = copy.deepcopy(self.batches)
        b[-1].append({"updatePageElementTransform": {"objectId": oid, "applyMode": "RELATIVE", "transform": {
            "scaleX": 1, "scaleY": 1, "translateX": 9_000_000, "translateY": 0, "unit": "EMU"}}})
        self.assertTrue(any("half the page" in p for p in check_requests.check(b, self.profile)))

    def test_a_small_nudge_passes(self):
        t = {"applyMode": "RELATIVE", "transform": {"scaleX": 1, "scaleY": 1, "translateX": 0,
                                                    "translateY": 12700, "unit": "EMU"}}
        self.assertEqual(self.moved(t), [])


class TestInsertIndexType(unittest.TestCase):
    def test_insert_index_must_be_a_whole_number(self):
        p = json.loads(read(PROFILE))
        p["insert_index"] = "2"
        self.assertTrue(any("insert_index" in x for x in check_profile(p)))


if __name__ == "__main__":
    unittest.main()


class TestDividerKeepsDeckTextStyle(unittest.TestCase):
    """Clearing a box and inserting into it gives the text the style of the box's final newline, which
    on a live deck was not bold, so a divider title lost its bold. The new text must instead go in at
    index 0, where it takes the style of the existing first run, and the old text be deleted after it."""

    def divider_requests(self, md):
        man, reqs, r = export_md(md)
        self.assertEqual(r.returncode, 0, r.stdout)
        sid = next(s["slide_id"] for s in man["slides"] if s["kind"] == "divider")
        dup = next(q["duplicateObject"] for q in reqs if "duplicateObject" in q
                   and q["duplicateObject"]["objectIds"][q["duplicateObject"]["objectId"]] == sid)
        title = dup["objectIds"]["existing_div_title"]
        return [q for q in reqs if next(iter(q.values())).get("objectId") == title]

    def assert_replaced_in_place(self, rs, text):
        names = [next(iter(q)) for q in rs]
        self.assertTrue(rs, "no requests touch the box")
        self.assertFalse(any(q.get("deleteText", {}).get("textRange", {}).get("type") == "ALL" for q in rs),
                         "the box is cleared before the text goes in, so the text loses the deck's style")
        self.assertEqual(rs[0], {"insertText": {"objectId": rs[0]["insertText"]["objectId"], "text": text,
                                                "insertionIndex": 0}})
        n = len(text.encode("utf-16-le")) // 2
        self.assertIn({"deleteText": {"objectId": rs[0]["insertText"]["objectId"],
                                      "textRange": {"type": "FROM_START_INDEX", "startIndex": n}}}, rs)
        self.assertEqual(names[-1], "deleteText")

    def test_divider_title_keeps_the_deck_style(self):
        md = "---\nmarp: true\n---\n\n<!-- _class: divider -->\n\n# Delivery plan \U0001F680\n"
        title = self.divider_requests(md)
        self.assert_replaced_in_place(title, "Delivery plan \U0001F680")

    def test_subtitle_keeps_the_deck_style(self):
        with tempfile.TemporaryDirectory() as d:
            p = json.loads(read(PROFILE))
            p["divider"]["subtitle_id"] = "existing_div_sub"
            pp = os.path.join(d, "profile.json")
            with open(pp, "w") as f:
                json.dump(p, f)
            dp = os.path.join(d, "deck.md")
            with open(dp, "w") as f:
                f.write("---\nmarp: true\n---\n\n<!-- _class: divider -->\n\n# Delivery plan\n\n"
                        "<div class=\"sub\">Phases and milestones</div>\n")
            out = os.path.join(d, "out")
            self.assertEqual(marp_to_slides.main([dp, "--profile", pp, "--out", out]), 0)
            batches, _ = check_requests.load_batches(out)
            self.assertEqual(check_requests.check(batches, load_profile(pp)), [])
        reqs = [q for b in batches for q in b]
        dup = next(q["duplicateObject"] for q in reqs if "duplicateObject" in q)
        sub = dup["objectIds"]["existing_div_sub"]
        rs = [q for q in reqs if next(iter(q.values())).get("objectId") == sub]
        self.assert_replaced_in_place(rs, "Phases and milestones")

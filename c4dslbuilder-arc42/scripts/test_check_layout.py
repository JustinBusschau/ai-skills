#!/usr/bin/env python3
"""Tests for check_layout.py. Run: python3 -B -m unittest test_check_layout.py (from this folder, -B so no __pycache__ lands in the skill)."""

import json
import os
import shutil
import tempfile
import unittest

from check_layout import SECTIONS, check


def build_valid_project(base):
    with open(os.path.join(base, ".c4dslbuilder"), "w", encoding="utf-8") as handle:
        json.dump({"rootFolder": "src", "homepageName": "Overview"}, handle)
    src = os.path.join(base, "src")
    os.makedirs(os.path.join(src, "_diagrams"))
    with open(os.path.join(src, "_diagrams", "structurizr-Containers.mmd"), "w", encoding="utf-8") as handle:
        handle.write("graph LR\n  a --> b\n")
    with open(os.path.join(src, "overview.md"), "w", encoding="utf-8") as handle:
        handle.write("## What we propose\n\nText.\n\n[Containers](./_diagrams/structurizr-Containers.mmd)\n")
    for name in SECTIONS:
        number = int(name[:2])
        folder = os.path.join(src, name)
        os.makedirs(folder)
        slug = name[3:].lower().replace(" ", "-")
        body = f"## {number}.1 First part\n\nText.\n\n```bash\n# a shell comment, not a heading\n```\n"
        if number == 5:
            body += "\n[Containers](../_diagrams/structurizr-Containers.mmd)\n"
        with open(os.path.join(folder, slug + ".md"), "w", encoding="utf-8") as handle:
            handle.write(body)
    return src


class CheckLayoutTests(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.mkdtemp()
        self.src = build_valid_project(self.base)

    def tearDown(self):
        shutil.rmtree(self.base)

    def section_file(self, number):
        folder = os.path.join(self.src, SECTIONS[number - 1])
        return os.path.join(folder, os.listdir(folder)[0])

    def append(self, path, text):
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text)

    def assert_problem(self, fragment):
        problems, _ = check(self.base)
        self.assertTrue(problems, "expected at least one problem")
        self.assertTrue(
            any(fragment in problem for problem in problems),
            f"no problem mentions {fragment!r}: {problems}",
        )

    def test_valid_project_passes_and_checks_every_file_and_link(self):
        problems, counts = check(self.base)
        self.assertEqual(problems, [])
        self.assertEqual(counts["files"], 13)
        self.assertEqual(counts["links"], 2)

    def test_missing_config_is_reported(self):
        os.remove(os.path.join(self.base, ".c4dslbuilder"))
        self.assert_problem("not found")

    def test_missing_overview_is_reported(self):
        os.remove(os.path.join(self.src, "overview.md"))
        self.assert_problem("needs an overview.md")

    def test_missing_section_folder_is_reported(self):
        shutil.rmtree(os.path.join(self.src, "07 Deployment view"))
        self.assert_problem("missing section folder")

    def test_misnamed_section_folder_is_reported(self):
        os.rename(
            os.path.join(self.src, "08 Cross-cutting concepts"),
            os.path.join(self.src, "08 Crosscutting concepts"),
        )
        self.assert_problem("not an arc42 section name")

    def test_two_markdown_files_in_a_section_are_reported(self):
        self.append(os.path.join(self.src, SECTIONS[1], "extra.md"), "## 2.9 Extra\n")
        self.assert_problem("expected exactly one Markdown file")

    def test_level_one_heading_in_section_is_reported(self):
        path = self.section_file(3)
        with open(path, encoding="utf-8") as handle:
            body = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("# 3. Context and scope\n\n" + body)
        self.assert_problem("level-1 heading")

    def test_level_one_heading_in_overview_is_reported(self):
        self.append(os.path.join(self.src, "overview.md"), "\n# Overview\n")
        self.assert_problem("level-1 heading")

    def test_heading_numbered_for_another_section_is_reported(self):
        self.append(self.section_file(4), "\n## 5.2 Misplaced\n")
        self.assert_problem("numbered 5 but the file is in section 4")

    def test_broken_diagram_link_is_reported(self):
        self.append(self.section_file(6), "\n[Runtime](../_diagrams/structurizr-Missing.mmd)\n")
        self.assert_problem("does not resolve")

    def test_link_with_wrong_depth_is_reported(self):
        self.append(self.section_file(7), "\n[Deploy](./_diagrams/structurizr-Containers.mmd)\n")
        self.assert_problem("does not resolve")

    def test_setext_level_one_heading_is_reported(self):
        self.append(self.section_file(3), "\nContext and scope\n=================\n")
        self.assert_problem("level-1 heading")

    def test_setext_level_two_heading_is_not_reported(self):
        self.append(self.section_file(3), "\nA sub-part\n----------\n")
        problems, _ = check(self.base)
        self.assertEqual(problems, [])

    def test_broken_link_with_title_is_reported(self):
        self.append(self.section_file(6), '\n[Runtime](../_diagrams/structurizr-Missing.mmd "Runtime")\n')
        self.assert_problem("does not resolve")

    def test_resolving_link_with_title_is_counted(self):
        self.append(self.section_file(5), '\n[Again](../_diagrams/structurizr-Containers.mmd "Containers")\n')
        problems, counts = check(self.base)
        self.assertEqual(problems, [])
        self.assertEqual(counts["links"], 3)

    def test_broken_angle_bracket_link_with_space_is_reported(self):
        self.append(self.section_file(6), "\n[Runtime](<../_diagrams/structurizr-My View.mmd>)\n")
        self.assert_problem("does not resolve")

    def test_heading_after_mixed_fences_is_reported(self):
        self.append(self.section_file(2), "\n~~~\n```\n~~~\n# Real heading\n")
        self.assert_problem("level-1 heading")

    def test_heading_inside_longer_fence_is_not_reported(self):
        self.append(self.section_file(2), "\n````markdown\n```\n# example heading\n```\n````\n")
        problems, _ = check(self.base)
        self.assertEqual(problems, [])

    def test_stray_markdown_file_at_root_is_reported(self):
        self.append(os.path.join(self.src, "notes.md"), "## Notes\n")
        self.assert_problem("only overview.md")

    def test_numbered_extra_section_after_glossary_is_accepted(self):
        folder = os.path.join(self.src, "13 Appendix")
        os.makedirs(folder)
        self.append(os.path.join(folder, "appendix.md"), "## A.1 Detail\n")
        problems, counts = check(self.base)
        self.assertEqual(problems, [])
        self.assertEqual(counts["files"], 14)

    def test_extra_section_file_is_still_checked(self):
        folder = os.path.join(self.src, "13 Appendix")
        os.makedirs(folder)
        self.append(os.path.join(folder, "appendix.md"), "# Appendix\n")
        self.assert_problem("level-1 heading")

    def test_unnumbered_extra_section_is_accepted(self):
        folder = os.path.join(self.src, "proposal")
        os.makedirs(folder)
        self.append(os.path.join(folder, "proposal.md"), "## What we propose\n")
        problems, counts = check(self.base)
        self.assertEqual(problems, [])
        self.assertEqual(counts["files"], 14)

    def test_extra_folder_sorting_among_sections_is_reported(self):
        os.makedirs(os.path.join(self.src, "05b Data model"))
        self.assert_problem("sorts among the arc42 sections")

    def test_extra_folder_starting_with_punctuation_is_reported(self):
        os.makedirs(os.path.join(self.src, "-draft notes"))
        self.assert_problem("sorts among the arc42 sections")

    def test_misnamed_arc42_number_is_still_reported(self):
        os.makedirs(os.path.join(self.src, "12 Terms"))
        self.assert_problem("not an arc42 section name")


if __name__ == "__main__":
    unittest.main()

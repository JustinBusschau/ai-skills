#!/usr/bin/env python3
"""Check that a C4-DSL-Builder project follows the arc42 folder layout.

Usage: python3 check_layout.py <repository root>

Reads .c4dslbuilder for the root folder, then checks:
- overview.md exists at the root folder, and no other Markdown file sits
  beside it (the builder merges every root Markdown file into the Overview)
- each arc42 section folder exists with its exact name, and no other folder
  uses a section number from 01 to 12
- each arc42 section folder holds exactly one Markdown file
- no Markdown file in the root, a section folder, or an extra section folder
  (any other folder the builder renders, such as "13 Appendix" or "proposal",
  which must be named so it sorts after "12 Glossary")
  contains a level-1 heading, ATX ("# ...") or setext (a line of "="), outside
  code fences (the folder name supplies it)
- numbered headings in a numbered folder use that folder's number
- every link to a .mmd file resolves to an existing file, including links
  with a title or an angle-bracketed path

Sub-folders inside section folders are not checked.

Prints each problem and exits with 1 if there are any, otherwise prints a
summary and exits with 0. Standard library only.
"""

import json
import os
import re
import sys
from urllib.parse import unquote

SECTIONS = [
    "01 Introduction and goals",
    "02 Architecture constraints",
    "03 Context and scope",
    "04 Solution strategy",
    "05 Building block view",
    "06 Runtime view",
    "07 Deployment view",
    "08 Cross-cutting concepts",
    "09 Architecture decisions",
    "10 Quality requirements",
    "11 Risks and technical debt",
    "12 Glossary",
]

# A link destination is either <anything but '>'> or a run without spaces,
# optionally followed by a title in quotes or parentheses.
LINK = re.compile(
    r"\]\(\s*(?:<([^>\n]+)>|([^\s()<>]+))"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)"
)
NUMBERED_HEADING = re.compile(r"^#{2,6}\s+(\d+)(?:\.\d+)*\.?\s")
ATX_H1 = re.compile(r"^ {0,3}#(\s|$)")
SETEXT_H1 = re.compile(r"^ {0,3}=+\s*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
CLOSING_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})\s*$")
NUMBERED_FOLDER = re.compile(r"^(\d\d)\s")
# The builder sorts with localeCompare, which puts digits and punctuation
# before letters, so an unnumbered extra must start with a letter.
UNNUMBERED_EXTRA = re.compile(r"^[^\W\d_]")


def markdown_files(folder):
    """Markdown files the builder would read (it skips names starting with _)."""
    return sorted(
        f for f in os.listdir(folder)
        if f.lower().endswith(".md") and not f.startswith("_")
        and os.path.isfile(os.path.join(folder, f))
    )


def mmd_targets(line):
    for angled, bare in LINK.findall(line):
        target = angled or bare
        if target.endswith(".mmd"):
            yield target


def check_file(path, section_number, problems, counts):
    counts["files"] += 1
    fence = None  # (character, length) of the open fence, if any
    previous = ""
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    for number, line in enumerate(lines, start=1):
        marker = FENCE.match(line)
        if fence is None and marker:
            fence = (marker.group(1)[0], len(marker.group(1)))
            previous = ""
            continue
        if fence is not None:
            closing = CLOSING_FENCE.match(line)
            if closing and closing.group(1)[0] == fence[0] and len(closing.group(1)) >= fence[1]:
                fence = None
            continue
        if ATX_H1.match(line):
            problems.append(
                f"{path}:{number}: level-1 heading found. The folder name "
                f"supplies the page heading, so start at '##'."
            )
        elif SETEXT_H1.match(line) and previous.strip() and not previous.lstrip().startswith("#"):
            problems.append(
                f"{path}:{number - 1}: level-1 heading found (underlined with '='). "
                f"The folder name supplies the page heading, so start at '##'."
            )
        match = NUMBERED_HEADING.match(line)
        if section_number is not None and match and int(match.group(1)) != section_number:
            problems.append(
                f"{path}:{number}: heading is numbered {match.group(1)} but "
                f"the file is in section {section_number}."
            )
        for target in mmd_targets(line):
            counts["links"] += 1
            if target.startswith(("http://", "https://")):
                continue
            resolved = os.path.normpath(
                os.path.join(os.path.dirname(path), unquote(target))
            )
            if not os.path.isfile(resolved):
                problems.append(
                    f"{path}:{number}: diagram link '{target}' does not "
                    f"resolve (looked for {resolved}). Run 'c4dslbuilder dsl' "
                    f"or fix the path."
                )
        previous = line


def check(repo_root):
    problems = []
    counts = {"files": 0, "links": 0}

    config_path = os.path.join(repo_root, ".c4dslbuilder")
    if not os.path.isfile(config_path):
        return [f"{config_path}: not found. Is this a C4-DSL-Builder project?"], counts
    try:
        with open(config_path, encoding="utf-8") as handle:
            config = json.load(handle)
    except (OSError, ValueError) as error:
        return [f"{config_path}: cannot read it as JSON ({error})."], counts

    root = os.path.join(repo_root, config.get("rootFolder") or "src")
    if not os.path.isdir(root):
        return [f"{root}: root folder not found."], counts

    overview = os.path.join(root, "overview.md")
    if os.path.isfile(overview):
        check_file(overview, None, problems, counts)
    else:
        problems.append(f"{overview}: missing. The root folder needs an overview.md.")
    for name in markdown_files(root):
        if name != "overview.md":
            problems.append(
                f"{os.path.join(root, name)}: only overview.md belongs at the root "
                f"folder. The builder merges every root Markdown file into the "
                f"Overview page, so move this into a section or a '_' folder."
            )

    present = {
        name for name in os.listdir(root)
        if os.path.isdir(os.path.join(root, name))
    }
    extras = []
    for name in sorted(present):
        if name.startswith("_") or name in SECTIONS:
            continue
        numbered = NUMBERED_FOLDER.match(name)
        if numbered and int(numbered.group(1)) <= len(SECTIONS):
            problems.append(
                f"{os.path.join(root, name)}: not an arc42 section name. "
                f"Expected one of: {', '.join(SECTIONS)}. Extra sections "
                f"use 13 or above, or no number."
            )
        elif not numbered and not UNNUMBERED_EXTRA.match(name):
            problems.append(
                f"{os.path.join(root, name)}: this extra folder sorts among the "
                f"arc42 sections. Start its name with a letter, or with a "
                f"number from 13 followed by a space (for example '13 Appendix')."
            )
        else:
            extras.append((name, int(numbered.group(1)) if numbered else None))

    for name in SECTIONS:
        folder = os.path.join(root, name)
        if name not in present:
            problems.append(f"{folder}: missing section folder.")
            continue
        files = markdown_files(folder)
        if len(files) != 1:
            problems.append(
                f"{folder}: expected exactly one Markdown file, found "
                f"{len(files)} ({', '.join(files) or 'none'})."
            )
        for file_name in files:
            check_file(os.path.join(folder, file_name), int(name[:2]), problems, counts)

    for name, number in extras:
        folder = os.path.join(root, name)
        for file_name in markdown_files(folder):
            check_file(os.path.join(folder, file_name), number, problems, counts)

    if counts["files"] == 0:
        problems.append(f"{root}: no Markdown files were checked.")

    return problems, counts


def main(argv):
    if len(argv) != 2:
        print("Usage: python3 check_layout.py <repository root>", file=sys.stderr)
        return 2
    problems, counts = check(argv[1])
    for problem in problems:
        print(problem)
    if problems:
        print(f"\n{len(problems)} problem(s) found.")
        return 1
    print(f"Layout OK: {counts['files']} Markdown files and {counts['links']} diagram links checked.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

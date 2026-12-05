---
# Copy this file to the root of the study repository as Revision-Subject-Profile.md
# and fill in every field. The exam-revision-* skills read it before they write
# anything, and scripts/check_revision_output.py reads the fields in this block.
# Lists use "  - item" lines. A value of "none" means the subject has no such thing.
subject: <the subject, for example Fluid dynamics>
qualification: <the exam or assessment, for example University Year 2 Fluid Mechanics>
authority: <the body that sets and marks the exam, whose answer wins a disagreement>
authority_sources:
  - <the syllabus or specification>
  - <mark schemes, examiner reports, or the course handbook>
jurisdiction: <the country whose law and practice is examined, or none>
unit_label: <what the exam calls its parts, for example Module, Unit, or Paper>
item_label: <what the syllabus calls a numbered point, for example syllabus item or learning outcome>
file_prefix: <the filename prefix for one unit, for example Mod<n> or FM<n>>
output_folder: <where outputs for one unit are saved, relative to the repository root>
syllabus: <a glob for the syllabus file, for example Specs/*yllabus*.pdf, or none>
past_papers: <the folder holding past papers, or none>
reading_list: <a glob for the reading list, or none>
standards_output: <path to an output standard in the repository, or none>
standards_image: <path to an image standard in the repository, or none>
official_image_sources:
  - <sources whose diagrams count as official for this subject, or none>
anki_deck_name: <deck name pattern, for example Fluid Mechanics <unit_label> <n>>
leak_check_terms:
  - <words that belong only to this subject, used to catch them leaking into other subjects>
allow_terms:
  - <words from other subjects' leak lists that are legitimate here, or leave empty>
---

# Revision subject profile: <subject>

The exam-revision skills read the prose sections below as guidance. Keep each one short.

## Context the exam expects

<One or two sentences on the context answers must be set in. For example: "Answers are
examined on UK law and UK practice." Write "No particular jurisdiction." where the subject
has none, such as physics.>

## Primary sources for checking facts

- <the sources a fact must be checked against, most authoritative first>

## Facts that change over time

- <categories of time-sensitive fact for this subject, for example regulations, published
  standards, or current records. Write "None expected." for a stable subject.>

## Typical look-alikes and discriminators

- <pairs of things learners confuse, used as examples when the skills build comparison
  tables. For example "laminar against turbulent flow", "mortise and tenon against bridle joint".>

## Visual topics

- <the kinds of diagram that usually help in this subject, for example velocity profiles,
  free-body diagrams, or joint cross-sections>

## Abbreviations the study group already knows

- <abbreviations that can stay unexplained on slides>

---
name: exam-revision-revision-notes
description: Turn the narrative notes for one syllabus item of any examination (for example a BBKA beekeeping module, a fluid dynamics unit, an astrophysics paper, or a carpentry qualification) into a short revision sheet of facts to know cold and the traps that lose marks, with compact labelled official diagrams where relevant. Use when the user wants a condensed recall sheet, a "be 100% sure" list, a list of traps or wrong answers, or revision material to use after the narrative notes are understood, for example "revision sheet for 3.10", "traps for item 2.14", or "turn this notes file into a final recall sheet". Use alongside exam-revision-notebook-notes, exam-revision-review, exam-revision-anki-deck, and exam-revision-marp-deck.
---

## When to use

Use this skill when the user wants the condensed, drillable half of one syllabus item: the facts to hold in the head and the mistakes to avoid. It is deliberately separate from `exam-revision-notebook-notes`, whose file explains the material and should be understood first.

Inputs, in order of preference:

- An existing `<prefix>_Item_<x.y>_notes.md` file. Treat it as the source of truth and extract from it, adding no new facts.
- An old-standard notes file that still contains "Be 100% sure", "Traps", and "Volatile facts" sections. Extract those sections, convert them to this standard, and leave the original notes file to be updated by `exam-revision-notebook-notes`.
- A named topic with no notes file. Run `exam-revision-notebook-notes` first, then work from its output.

## The subject profile

Everything specific to one subject comes from `Revision-Subject-Profile.md` at the root of the study repository. Read it first, and follow "The subject profile" and "Study-repository standards" sections of `~/.claude/skills/exam-revision-review/SKILL.md`, which say what to do when the profile or a standard is missing. Never carry vocabulary, examples, sources, or context from one subject into another. The examples in this skill come from several subjects to show shape, not content.

`<prefix>` below means the profile's `file_prefix` with the unit number filled in (for BBKA, `Mod3`), and "the authority" means the profile's `authority`.

## What to do

### 1. Read the notes file in full

Read the narrative section as well as the blocks you are extracting, so the condensed bullets stay in the same order and use the same vocabulary. If the notes file contains a `Be 100% sure` or `Traps` section, those are the raw material. If it does not, derive the sheet from the narrative, using only facts that appear there.

### 2. Resolve source disagreements and date current facts

The authority wins where sources disagree on an examinable fact, because it sets the questions. State the authority's answer plainly in the sheet. Do not copy an old bullet that asked the reader to check which source to quote, and do not present two competing answers as equally acceptable.

The sheet adds no new facts, so it is only as current as the notes it comes from. If the sheet carries any time-sensitive fact, put one line under the title: `**Currency:** Time-sensitive facts in this sheet are current at <date>.`, copying the date from the notes file's currency line, not today's date. If the notes file has time-sensitive facts but no currency line (an old-standard file), say so in your reply and ask whether to re-check those facts now (and date the sheet today) or to leave them out of the sheet. Replace any old re-check instruction with the currency line, keeping the underlying fact. If nothing is time-sensitive, omit the line.

### 3. Write the two blocks

**Be certain.** A list of short, self-contained bullets. Every fact must already appear in the notes. Values in **bold**, no new explanations, and at most about 25 words per bullet. Follow the order of the narrative so the sheet reads as a summary of the same material. Do not turn it into prose.

**Traps.** The old traps section, or the wrong turns implied by the notes. Each trap carries three things: the wrong answer, the right answer, and the reason the wrong one is tempting. Use the pattern in the template. A trap without a reason is not learnable.

Never include cover-and-recall questions, a narrative, a volatile-facts section, past-paper references, mark allocations, "most examinable" framing, or any scaffolding that talks about the scaffolding.

### 4. Add a labelled diagram where the item has one

Use only the profile's `official_image_sources`, from the unit's shared `images/` folder, following the standards section of `exam-revision-review`. Never use a file from `images/third-party/`, never substitute a web image, and never generate an examinable diagram. A condensed sheet carries at most one or two images, placed immediately after the bullet or block they support, so the sheet stays drillable.

Prefer a `_labelled` image. Where the only official figure has parts marked A, B, C, and so on, use the `_lettered` image and put the legend directly beneath it:

```markdown
![<Subject of the figure> with parts marked](images/<prefix>_<Figure>_lettered.png)
*A: <name>, B: <name>, C: <name>.*
```

**Image size.** Displayed images must fit within about 600 px wide and 750 px high. Keep the Markdown image form when the file already fits. If it does not, use one HTML tag with only a `width` attribute, set to the image's width multiplied by the smaller of 600 divided by its width and 750 divided by its height. Setting width alone keeps the shape and keeps both limits. Read the pixel size with `sips -g pixelWidth -g pixelHeight <file>` on macOS or `file <file>` elsewhere, or let the checker report it. Do not rotate an image, and do not shrink labels until they are unreadable.

Verify every legend name against the notes file and an official source. Keep captions free of paper dates, sittings, and question numbers, and record provenance in `images/PROVENANCE.md`. If the notes file has no diagram and no suitable official one exists, omit the image.

### 5. Check the output before handing back

**Machine check.** Run the checker, passing the notes file as the source:

```bash
python3 -B ~/.claude/skills/exam-revision-review/scripts/check_revision_output.py --type revision-notes <sheet.md> \
  --profile <repo>/Revision-Subject-Profile.md --source <notes.md>
```

Exit 0 means no errors. Exit 1 means errors: fix each one and run it again until it exits 0. Exit 2 means the command or a file was wrong, which is not a pass. A warning that a value "appears in none of the source files" means the sheet states something the notes do not: remove it, or fix the notes first. If `python3` is unavailable, say the machine check did not run and carry out its checks by hand.

**Self-review against the brief.** Re-read the sheet beside the notes and answer each question with evidence:

1. Can every Be certain bullet be found in the notes? Name any that cannot.
2. Does every trap's correct answer agree with the notes, and is each trap a mistake a learner would plausibly make?
3. Do the bullets follow the order of the narrative?
4. Is there any word, example, source, or context from a different subject?

**Report in your reply:** the checker's result, your answers to the four questions, and anything you fixed because of them.

## Document template

```markdown
# <unit_label> <n> · Item <x.y> · <the full syllabus wording of the item>

**Currency:** Time-sensitive facts in this sheet are current at <date from the notes file>.

## Be certain

- <condensed fact, values in bold>
- <condensed fact>

![<Diagram supporting the bullet above>](images/<prefix>_<Topic>_labelled.png)
*<Short caption, or A: label, B: label when the source is lettered>*

## Traps

- **Trap:** <the wrong answer> → **Correct:** <the right answer>, because <reason>.
```

Use the same full syllabus title as the notes file, verified against the syllabus. Omit the currency line where there are no time-sensitive facts. Adapt the number of bullets to the item: a narrow item may need only three or four, and a broad one twenty or more.

## Saving

Save beside the notes file as:

```
<prefix>_Item_<item number>_revision-notes.md
```

If the sheet already exists, the user may have edited it by hand. Do not overwrite it. Ask whether to edit it in place, keeping their changes, or to save under another name. For a batch conversion, one sheet per syllabus item is the expected shape.

## Language and style

British English, Oxford comma, scientific binomials italicised in markdown, values in bold, and ranges written "5 to 8" rather than "5-8". No en dashes or em dashes anywhere, and no semicolons in their place. The trap arrow is `→` and is the only special character needed.

## Quality checklist before finishing

- The subject profile was read, and nothing from another subject appears in the sheet.
- Exactly one syllabus item is covered, with the full syllabus wording in the title.
- Every bullet is already supported by the notes file, and nothing new has been introduced.
- The Be certain block is short bullets, not prose, with values in bold.
- Every trap gives the wrong answer, the right answer, and the reason.
- Any diagram is a labelled official image, or a lettered image with a verified legend directly beneath it, fits the size limit, and is recorded in `images/PROVENANCE.md`.
- Where sources disagree, the authority's answer is taught as the answer.
- Any currency line carries the notes file's date, not today's, with no "volatile" or "re-check before the exam" wording.
- No narrative, no cover-and-recall questions, no volatile-facts section.
- No paper dates, question numbers, mark allocations, or exam-weighting language.
- The checker exits 0, and the self-review answers are in the reply.

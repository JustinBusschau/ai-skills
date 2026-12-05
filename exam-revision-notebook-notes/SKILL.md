---
name: exam-revision-notebook-notes
description: Produce narrative, notebook-ready revision notes for one specific syllabus item of any examination (for example a BBKA beekeeping module, a fluid dynamics unit, an astrophysics paper, or a carpentry qualification), with a cover-and-recall block, tables or lists where exact recall matters, and relevant labelled official diagrams. Use when the user names a syllabus item or a narrow exam topic to revise, for example "3.10 the statutory requirements and guidance relating to the Asian Hornet", "syllabus item 3.27", "revise 2.14 honey spoilage", "notes on boundary layer separation", or "notes on the main sequence". Also use when the user asks for notebook notes, copyable bullets, something to write out by hand, mnemonics or memory tricks for a list, or narrative explanation of a single syllabus point. For the separate condensed recall sheet, use exam-revision-revision-notes instead.
---

## When to use

Use this skill when the user has identified **one specific syllabus item** or a narrow topic and wants notes they can read, study from, and copy into a notebook. The trigger is a syllabus number, a quoted syllabus sentence, or a named topic.

This is the first of five revision outputs, and the others are built from it:

| The user wants | Use |
|---|---|
| Narrative notes for one syllabus item | **this skill**, `..._notes.md` |
| Condensed recall facts and traps for that item | `exam-revision-revision-notes`, `..._revision-notes.md` |
| A syllabus-mapped recap with a Q&A for a block | `exam-revision-review`, `..._recap.md` |
| Single-point Anki cards for a block | `exam-revision-anki-deck`, `..._anki.tsv` |
| A study-group presentation for a block | `exam-revision-marp-deck`, `..._marp.md` |

The notes are the authority for the other outputs.

**Guard against scope mismatch.** If the user names a range covering much of a unit, such as "3.13 to 3.17 varroa" or "all of Unit 2", this is the wrong tool on its own. Say so, and offer to write notes for each item in the range (one file per item) before `exam-revision-review` builds the block recap from them.

## The subject profile

Everything specific to one subject comes from `Revision-Subject-Profile.md` at the root of the study repository: the examining body (the "authority"), where the syllabus lives, the filename prefix, the trusted sources, the official image sources, and the jurisdiction the exam expects. Read it first, and follow "The subject profile" and "Study-repository standards" sections of `~/.claude/skills/exam-revision-review/SKILL.md`, which say what to do when the profile or a standard is missing. In short: ask for the profile fields once and offer to save them, never rebuild a missing standard from memory, and never carry vocabulary, examples, sources, or context from one subject into another. The examples in this skill come from several subjects to show shape, not content.

`<prefix>` below means the profile's `file_prefix` with the unit number filled in (for BBKA, `Mod3`), and "the authority" means the profile's `authority`.

## Do not interrogate

The user will arrive with a specific item. Ask only if the item is genuinely ambiguous, or if the subject profile is missing, and otherwise proceed directly.

## The learning model this serves

These design decisions follow how the user studies, so do not "improve" on them without reason:

- They are learning the subject, not just the exam. The notes must teach the material as it stands on its own and never be shaped by what has been examined.
- They re-read later and think about why the note was written as it was. Every fact must earn its place on its own merits, and re-reading must be an active recall event rather than comfortable recognition.
- They want certainty, not coverage. A short list they are certain of beats a long one they half know.
- They dislike scaffolding that talks about the scaffolding. Leave out preambles such as "why this is here".

## What to do

### 1. Pin the syllabus item and read the whole of it

Find the current syllabus with the profile's `syllabus` glob. Filenames often change with each sitting, so search rather than assume a fixed name (for BBKA, `find "Module Prep/Module 3" -iname "*yllabus*.pdf"`). Extract the text to get the exact item number and wording:

```bash
pdftotext -layout "<the file you found>" <scratch folder>/unit<n>.txt
```

If `pdftotext` is missing, read the PDF directly. If the subject has no syllabus document, ask the user for the exact wording of the item.

The wording tells you the breadth required. "Give a detailed account of" and "including" are instructions about how much to cover.

### 2. Read the syllabus verb, and let it set the recall type

| Syllabus verb | What is required | What to do |
|---|---|---|
| List, name, state, give | A specific set or a single fact | **Set out exactly.** A numbered list, and the structure that gives it shape. |
| Describe, give an account of | A narrative with detail | **Narrative, then the numbered component facts** so the shape survives. |
| Summarise, outline | Main points, concise | **Headings and a skeleton**, not detail. |
| Explain, state why, state how | Reasoning and mechanism | **Narrative in section 1**, without turning it into a memorise list. |
| Derive, calculate, show that | A method and a result | **The derivation or worked method step by step**, with each assumption named. |
| Identify, recognise, distinguish | Discriminators | **Set them out in a table**, side by side. |

### 3. Write section 1 as narrative, then give the recallable material as a table or a list

The single most important formatting rule. Section 1 reads as **well-formed prose that explains the material**, in the order a competent writer would explain it: what the thing is, how it works, why it matters, and where the exceptions lie. Do not write section 1 as a bullet list of facts.

Where a group of material has to be recalled exactly, put it in a table or a numbered list immediately after the narrative that introduces it. That applies to fixed sets and counts, sequences and life cycles, procedures and steps in order, equations and their terms, hard values, comparisons between two similar things, and anything with a discriminator. Never let the tables and lists replace the explanation.

Length: a syllabus item normally runs to **120 to 250 lines** of markdown. Longer where the item is broad, shorter where it is narrow.

### 4. Handle lists properly: structure first, mnemonic second

For every list of four or more items, and for every set the reader needs to recall as a whole, supply **both**:

- **A structure.** The reason the list is the shape it is: chronological, functional, spatial, or by classification. Name the structure explicitly, for example "these run in time, not in order of importance". A table whose rows are groups of two or three is itself a structure.
- **A mnemonic.** Only if one genuinely works, and in the narrative, never as an aside bolted onto a list.

Prefer the structure. Do not force bad mnemonics, because a weak one produces false confidence. Put the count in the list itself where the number matters.

### 5. Leave the condensed recall sheet to the companion skill

Do not write a "Be 100% sure" or "Traps" section here. Those live in the separate `..._revision-notes.md` file produced by `exam-revision-revision-notes`, to be used after the narrative is understood. Notes explain, and revision notes drill.

The cover-and-recall questions stay here, because they test whether the reader can engage with the narrative at all.

### 6. Resolve source disagreements, and date the current facts

Two rules shape what goes into the prose:

- **The authority wins.** Where an authority source (the syllabus, a mark scheme, the authority's guidance, or its position statements) disagrees with another source on an examinable fact, teach the authority's version as the answer, because it sets the questions. A one-sentence aside about the other version is fine when it prevents confusion, but never leave the answer as "check which source to quote" or present both as equally acceptable.
- **Date what moves.** The profile's "Facts that change over time" section lists what changes in this subject (for example regulations, published standards, product names, or records). State such facts plainly, check them against a primary source today, and add one line after the cover-and-recall block: `**Currency:** Time-sensitive facts in this note are current at <today's full date>.` If nothing in the item is time-sensitive, omit the line. Do not write "volatile", "re-check before the exam", or "verify this before sitting".

Where a claim cannot be settled even with this precedence rule, keep it and mark it plainly in the prose as **unverified**, with the competing versions and the one the authority's answer uses. Say so in your reply.

### 7. Never refer to past exam questions in the notes

The notes must contain no paper dates or sittings, question numbers, mark allocations, "asked in" or "most examinable" framing, and no study-plan references. A fact taken from a past paper is still a fact: write it and leave the paper out. Section 1 must cover the whole syllabus item, including anything never examined.

### 8. Include a relevant diagram where one exists

Use only the profile's `official_image_sources`, keep every image in the unit's shared `images/` folder, and create that folder and `PROVENANCE.md` as the standards section of `exam-revision-review` describes. Never use a file from `images/third-party/`, never substitute a web image, and never generate an examinable diagram.

Where the item turns on something visual, include at least one diagram, of the kinds the profile's "Visual topics" section lists (for example hive anatomy in beekeeping, a velocity profile in fluid dynamics, a Hertzsprung-Russell diagram in astrophysics, or a joint cross-section in carpentry). Put it in section 1 immediately after the paragraph or table it illustrates, never in the cover-and-recall block.

Use a `_labelled` image where one exists. If the only official diagram has parts marked A, B, C, and so on, use that `_lettered` image and put the legend directly beneath it, for example:

```markdown
![<Subject of the figure> with parts marked](images/<prefix>_<Figure>_lettered.png)
*A: <name>, B: <name>, C: <name>.*
```

**Image size.** Displayed images must fit within about 600 px wide and 750 px high. Keep the Markdown image form when the file already fits. If it does not, use one HTML tag with only a `width` attribute, set to the image's width multiplied by the smaller of 600 divided by its width and 750 divided by its height. Setting width alone keeps the shape and keeps both limits. Read the pixel size with `sips -g pixelWidth -g pixelHeight <file>` on macOS or `file <file>` elsewhere, or let the checker report it. Do not rotate an image, and do not shrink labels until they are unreadable.

The legend is part of the note, so verify every name against the syllabus or a primary source. Do not add paper dates, sittings, or question numbers to the caption or alt text, and record the source in `images/PROVENANCE.md` instead. If no official diagram is available, omit the image rather than substitute an unsourced one.

### 9. Save the file

To the profile's `output_folder` for the unit:

```
<prefix>_Item_<item number>_notes.md
```

For example `Mod3_Item_3.10_notes.md` or `FM2_Item_2.3_notes.md`.

If the file already exists, the user may have edited it by hand. Do not overwrite it. Ask whether to edit it in place, keeping their changes, or to save under another name. If it is an old-standard file with "Be 100% sure", "Traps", or "Volatile facts" sections, offer to run `exam-revision-revision-notes` on it first so those sections are carried into a revision sheet, then edit the notes in place: remove those sections, keep the narrative, and add the currency line where needed.

### 10. Check the output before handing back

**Machine check.** Run the checker on the saved file:

```bash
python3 -B ~/.claude/skills/exam-revision-review/scripts/check_revision_output.py --type notes <notes.md> \
  --profile <repo>/Revision-Subject-Profile.md
```

Exit 0 means no errors. Exit 1 means errors: fix each one and run it again until it exits 0. Exit 2 means the command or a file was wrong, which is not a pass. Read every warning and fix it or say in your reply why it stands. If `python3` is unavailable, say the machine check did not run and carry out its checks by hand. The checker tests form, not truth.

**Self-review against the brief.** Re-read the finished notes as a learner meeting the item for the first time, and answer each question with evidence:

1. Compare the title with the extracted syllabus text word by word. Is it identical, apart from the capitalisation and punctuation changes in the template rules?
2. Split the syllabus wording into its clauses (each "including", each listed element). Where in section 1 is each one covered? Name any clause with no home.
3. Does the depth match the syllabus verb, as the table in step 2 sets out?
4. Which facts did you check against a primary source in this session, which are marked **unverified**, and is any fact left that is neither?
5. Is there any word, example, source, or context from a different subject?
6. Could a learner answer the cover-and-recall questions from section 1 alone?

**Report in your reply:** the checker's result (errors and any warnings you left, with the reason), your answers to the six questions, and anything you fixed because of them.

## Document template

Use this shape. Adapt the number of section 1 blocks to the item, but keep the cover-and-recall block and section 1.

```markdown
# <unit_label> <n> · Item <x.y> · <the full syllabus wording of the item>

## Cover and recall

Answer these <three or four> cold, before you read anything below.

1. <question, phrased the way the material is normally asked>
2. <question>
3. <question>

**Currency:** Time-sensitive facts in this note are current at <full date>.

## 1. <The topic>

<narrative paragraphs explaining the material>

| <Comparison or set, when one is needed> | |
|---|---|
| | |

1. <Numbered list, when the set or sequence has to be recalled exactly>
2. 

![<Diagram supporting this section>](images/<prefix>_<Topic>_labelled.png)
*<Short caption, or A: label, B: label when the source is lettered>*
```

Nothing goes between the title and the cover-and-recall block: no exam evidence block, certainty target, verification line, provenance table, or "my own hooks" section. The currency line follows the questions only where needed.

The title carries the full syllabus wording, verbatim. Never a shortened or paraphrased form. Extract the item from the syllabus, capitalise the first letter, drop the trailing full stop, italicise binomial names, and replace any en dash with a colon. If the wording of an item includes a bracketed list, such as "(including the effect of water content, storage temperature and the presence of yeast)", that list must appear in the title.

## Verify facts against a primary source

Do not check a fact against another file in the repository, because material drifts consistently across a notes file, its recap, and its deck. Check against:

- the **syllabus**, for the item's scope
- the **authority's mark schemes and guidance**, which win where they disagree with other sources
- the **primary sources listed in the subject profile**, in the order it gives them
- the relevant **textbook** from the reading list, where no primary source exists

## Language and style

British English, Oxford comma, scientific binomials italicised in markdown, and values in bold. Write ranges as "5 to 8", not "5-8". Never use en dashes or em dashes, and do not use semicolons in place of them.

## Quality checklist before finishing

- The subject profile was read, and nothing from another subject appears in the notes.
- Exactly one syllabus item is covered.
- The title carries the full syllabus wording, verified word by word.
- Every fact is checked against a primary source, or marked **unverified** in the prose where the authority precedence rule does not settle it.
- A cover-and-recall block of three or four questions comes before section 1.
- Section 1 is narrative prose with tables or numbered lists where recall needs them, and covers the whole syllabus item, including anything never examined.
- No "Be 100% sure", "Traps", or "Volatile facts" section.
- Any time-sensitive facts are covered by one currency line, with no "volatile" or "re-check before the exam" wording.
- Where sources disagree, the authority's answer is taught as the answer.
- Every list of four or more items has a stated structure, and a mnemonic only where one genuinely works.
- A relevant official diagram is included where one exists, fits the size limit, resolves from the unit folder, and is recorded in `images/PROVENANCE.md`.
- No paper dates, question numbers, mark allocations, or exam-weighting language anywhere, including image captions and alt text.
- No "why this is here" or similar preamble before any block.
- The checker exits 0, and the self-review answers are in the reply.

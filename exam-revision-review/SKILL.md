---
name: exam-revision-review
description: Build a syllabus-mapped revision recap with a self-testing Q&A for one block of any written examination (for example a BBKA beekeeping module, a university fluid dynamics unit, an astrophysics paper, or a carpentry qualification), saved as a markdown file the user can return to, with labelled diagrams in the content and unlabelled diagrams in the self-test questions. Use when the user asks to revise, recap, review, or prepare for an exam module, unit, or paper, asks for a revision session, study recap, topic summary, or Q&A to test comprehension, or names a section to cover, such as foulbrood, varroa, boundary layers, stellar evolution, or joinery. Also use when the user names a study block, a week of the study plan, or a past paper question they want covered. For per-item narrative notes use exam-revision-notebook-notes, and for the condensed recall sheet use exam-revision-revision-notes.
---

## When to use

Use this skill whenever the user wants revision material prepared for an examination, rather than an answer to one specific question. That covers:

- "help me revise for Module 3", "prepare a revision session on X", "recap X for me"
- "make me revision notes on Y", "summarise the syllabus section on Z"
- "test my understanding of X", "quiz me on Y", "give me a Q&A on X"
- "I have my exam in November, where should I start?"

Do not use this skill for a single factual question ("what is the causative organism of EFB?", "what is the Reynolds number?"). Answer that directly.

If the user already has a recap file and wants changes to it, edit that file in place rather than rebuilding it, unless they ask for a fresh pass.

## The subject profile

These skills work for any subject. Everything specific to one subject comes from `Revision-Subject-Profile.md` at the root of the study repository: the examining body (the "authority"), where the syllabus, past papers, and reading list live, the filename prefix for a unit, the trusted sources for checking facts, the official image sources, the jurisdiction the exam expects, and the Anki deck name. Read the profile before anything else.

- **No profile yet.** Ask the user, in one message using the question tool where possible, for the fields in `~/.claude/skills/exam-revision-review/references/subject-profile-template.md`, then offer to save the answers as the profile. If the material is plainly BBKA beekeeping (a BBKA syllabus, or files such as `Mod3_B_Invasive_Species_recap.md`), offer to copy `~/.claude/skills/exam-revision-review/references/profiles/bbka-beekeeping.md` instead.
- **Keep subjects apart.** The examples in this skill are drawn from several subjects to show the shape of good material. They are not content. Never carry vocabulary, examples, sources, legal context, or discriminator pairs from one subject into another subject's material. A fluid dynamics recap mentions no bees, and a beekeeping recap mentions no pipes.
- **Placeholders.** In this skill, `<prefix>` means the profile's `file_prefix` with the unit number filled in (for BBKA, `Mod3`), and "the authority" means the profile's `authority`.

### Study-repository standards

If the profile names `standards_output` or `standards_image`, read those files before a batch, and before creating or editing any file that carries visual material. If a named file cannot be found, ask the user where it is. If it is not available at all, do not recreate its rules or templates from memory: use only images already in the unit's `images/` folder and listed in its `PROVENANCE.md`, add no new images, and say so in your reply. If the profile sets `standards_image: none`, follow `~/.claude/skills/exam-revision-review/references/provenance-template.md` for image folders, naming, and provenance.

## The five outputs

This skill produces the recap only. The other four outputs have their own skills, because the user regenerates them on different schedules and may want one without the others:

| Order | Output | Skill | File |
|---|---|---|---|
| 1 | Narrative notes for each syllabus item | `exam-revision-notebook-notes` | `<prefix>_Item_<x.y>_notes.md` |
| 2 | Condensed facts and traps for each item | `exam-revision-revision-notes` | `<prefix>_Item_<x.y>_revision-notes.md` |
| 3 | Block recap and Q&A | **this skill** | `<prefix>_<Letter>_<Topic>_recap.md` |
| 4 | Single-point Anki cards for the block | `exam-revision-anki-deck` | `<prefix>_<Letter>_<Topic>_anki.tsv` |
| 5 | Study-group presentation for the block | `exam-revision-marp-deck` | `<prefix>_<Letter>_<Topic>_marp.md` |

The recap is built from the item notes and checked back against them, so the notes always come first. If the user asks for a full five-output pass, run the skills in the order shown. If the user asks for the recap alone and some items in the block have no notes file, say which items are missing and ask whether to write their notes first (recommended) or to build the recap for the remaining items only. Do not write recap material for an item that has no notes. At the end of the session, say which companion skills can be run against the saved file.

## What to do

### 1. Establish scope by asking, not by assuming

Ask for, in one message using the question tool where possible:

- **Which exam and unit.** Confirm the sitting date, since that determines which facts go stale and how soon the recap will.
- **Which section or topic.** Offer a menu drawn from the actual syllabus in the repository, not a generic list.
- **How deep.** A full syllabus-mapped recap, a rapid refresher, or a Q&A only.
- **Which of the companion outputs are wanted** (notes, revision notes, Anki deck, marp deck), unless the user has already asked for all five.

If the user has already named a topic and asked for a full treatment, do not interrogate them further. Proceed, then offer or run the companion skills as requested.

If the user names a past paper question, treat it as the seed for the block rather than as a paper walkthrough: identify the underlying syllabus item and block, then follow this workflow. The body of the recap still carries no paper references.

### 2. Read the source material

Work from the repository. Do not rely on memory for the recap.

- **Syllabus.** Find the current syllabus with the profile's `syllabus` glob. Filenames often change with each sitting, so search rather than assume a fixed name (for BBKA, `find "Module Prep/Module 3" -iname "*yllabus*.pdf"`). Extract the text, for example with `pdftotext -layout "<the file you found>" <scratch folder>/unit<n>.txt`, and list the numbered items so the recap can be mapped to them. If `pdftotext` is missing, read the PDF directly. If there is no syllabus at all (the profile says `none`), ask the user for the list of topics the exam covers and use it as the syllabus.
- **The item notes.** These are the substance. The recap is built from them, so that the notes carry the explanation and the recap carries the recall.
- **Past papers.** If the profile names a `past_papers` folder, extract every paper for the unit and work out what has been examined. **This is for your own preparation, not for the document.** It tells you which facts are safe, which phrasings the examiner prefers, and which self-test questions will be realistic. It appears in the recap only in the evidence table at the end. If the subject has no past papers, write realistic questions from the syllabus wording and omit the evidence table.
- **Reading list.** If the profile names a `reading_list`, check it so the recap can point at the right textbook chapters.
- **Diagrams.** Check the unit's shared `images/` folder and `images/PROVENANCE.md`, following the standards section above. Extract any further diagram the block needs from the profile's `official_image_sources` into that folder. Never use a file from `images/third-party/`, which holds the marp deck's third-party material, never substitute a web image, and never generate an examinable diagram.

### 3. Date the facts that move, and let the authority settle disagreements

Some material is stable (a life cycle, the Navier-Stokes equations, a classic joint) and some changes (regulations, published standards, records, outbreak figures). The profile's "Facts that change over time" section lists the categories for this subject. If the subject has none, there is no currency line.

The recap draws its facts from the notes, so it is only as current as they are. Use one currency line after the cover-and-recall block: `**Currency:** Time-sensitive facts in this recap are current at <date>.`, where the date is the earliest currency date among the notes files the recap draws on. You may use a later date only for a fact you have re-checked today against a primary source, and only when every time-sensitive fact in the recap has been re-checked. Do not add a "Volatile facts", "re-check before the exam", or "verify in the final week" section.

Check time-sensitive facts against the primary sources the profile lists, where they are reachable. If a source cannot be reached (no network, the site is down, the page has moved), do not present a remembered fact as checked. Include it only if still worth including, mark it plainly in the prose as **unverified**, and say so in your reply.

**Where the authority and another source disagree on an examinable fact, the authority wins.** It sets the questions. Teach the authority's answer, with at most a brief aside about the other version where it prevents confusion. Never leave a conflict unresolved as "check which source to quote", and never present two competing answers as equally acceptable.

### 4. Structure the recap

The recap is a **recall tool**, not a second set of notes. The notes carry the explanation, and the recap carries the tables, lists, and skeletons that can be reconstructed from memory. Follow this shape:

- **Title, then straight into the syllabus coverage table.** No introductory paragraph, no "revision recap for the November sitting" line, no list of primary sources. The table is the first thing in the document.
- **Syllabus coverage, always as a table, never as prose.** Columns Item, Requirement, and Section below. Quote or closely paraphrase each syllabus item and point at the numbered part of the recap that answers it. A topic that maps to a single item still gets a table, even with one row. Note any nearby items deliberately left out, so a gap reads as a decision rather than an oversight. **This table holds no information that is not in the body of the recap**, so it can be checked off item by item.
- **A cover-and-recall block** after the coverage table: the three to five questions that, answered cold, mean the block is known. One line of instruction, then the questions.
- **A currency line** after the cover-and-recall block when the block contains time-sensitive facts, as described in step 3.
- **The recap itself: tables and lists, not prose.** This is the defining rule. Set the material out as tables, numbered lists, and short bulleted skeletons. Where a set of facts only makes sense as a running account, and compressing it would lose something the reader needs, give **brief narrative** as well, but narrative is the exception. A good test: if a reader can reconstruct the answer from the table alone, the narrative is padding.
- **Organise by syllabus item, not by textbook chapter.** Number the blocks so the reader can tick them off against the syllabus.
- **Show the look-alikes and discriminators explicitly.** A table of discriminators is worth more than a paragraph of description. Use the pairs this subject's learners actually confuse (the profile lists typical ones), for example small hive beetle against wax moth in beekeeping, laminar against turbulent flow in fluid dynamics, or a mortise and tenon against a bridle joint in carpentry.
- **Give the numbers.** Sizes, dates, percentages, temperatures, durations, counts, and thresholds, in **bold**.
- **State the context the exam expects.** Follow the profile's "Context the exam expects". If the exam is set in a jurisdiction, give that jurisdiction's law and practice, not just the general principle. If the profile says there is no particular jurisdiction, add no national context.
- **Self-test questions and model answers.** Three tiers by mark band, labelled by the band rather than by the paper's sections: short questions worth one mark, structured questions worth a few marks, and long-answer questions. Use the authority's own mark bands where the past papers show them. Keep the mark allocation next to each question, because it tells the reader how much to write. Put the answers in HTML `<details>` blocks so the reader can attempt each question before reading the answer.
- **Close with a short "Take away"** of three or four points, being the things most likely to be lost under pressure.
- **The past paper evidence table goes at the bottom**, as an appendix, after the take away. Columns Paper, Question, Marks, Topic, and Item. No commentary around it. Omit it where the subject has no past papers.

Length: a substantial section of the syllabus justifies a substantial document, typically 300 to 600 lines. Do not pad a narrow topic out artificially, and do not truncate a broad one to the point that it is not examinable.

### 4a. Write the recap from the item notes, and check it back against them

The item notes carry the researched material, and the recap carries the recall skeleton. So:

- **Every fact in the recap must be in the notes.** A fact that appears only in the recap has not been taught, cannot be checked, and will be half-remembered.
- **Everything the notes teach that matters must be in the recap**, especially a figure, a threshold, a named list, a legal or standards reference, a sequence step, or a discriminator.
- **Where a note marks something uncertain**, with "not certain" or "unverified", the recap must carry the same marking or not state the claim. Never assert a doubtful fact as settled.
- **Where the notes show a disagreement between the authority and another source**, the recap teaches the authority's version as the answer.
- **The notes are the authority for the recap, but check the notes too.** Do not verify a figure against the recap, because material drifts consistently across a notes file, its recap, and its deck, and all three can be wrong together. Compare numbers literally rather than by eye: dates, temperatures, percentages, dosages, durations, distances, counts, thresholds, citations, and product names are the highest-risk items. Check them against the primary sources in the profile.

### 4b. Add diagrams to the content and the self-test questions

Images in the recap come from the profile's `official_image_sources` and live in the unit's shared `images/` folder, following the standards section above.

- **Content section:** use a `_labelled` image beside the table or list it supports. Where only a `_lettered` official figure exists, use that image and give the names in a legend immediately beneath it, for example `*A: anther, B: filament, C: petal.*`. The legend counts as content, so every name must already be supported by the item notes.
- **Self-test questions:** use an unlabelled version of the same diagram. A `_lettered` figure with the names absent is the normal choice, and a `_plain` figure works where the question asks for identification from appearance. Ask for one part or a set of parts, and put the legend in the model answer inside the `<details>` block:

  ```
  ![<Subject of the figure> with parts marked](images/<prefix>_<Figure>_lettered.png)

  Identify the structures marked A to C. (3 marks)

  <details>
  <summary>Answer</summary>

  A: <name>, B: <name>, C: <name>.
  </details>
  ```

- **Image size.** Displayed images must fit within about 600 px wide and 750 px high, which suits A4 or US Letter. Keep the Markdown image form when the file already fits. If it does not, use one HTML tag with only a `width` attribute, set to the image's width multiplied by the smaller of 600 divided by its width and 750 divided by its height, for example `<img src="images/<file>" alt="<description>" width="480">`. Setting width alone keeps the shape and keeps both limits. Read the pixel size with `sips -g pixelWidth -g pixelHeight <file>` on macOS or `file <file>` elsewhere, or let the checker in the final step report it and give the exact width. Do not rotate an image, and do not shrink labels until they are unreadable.
- Keep mark allocations on self-test questions, but keep paper dates, sittings, and question numbers out of the question, the caption, the alt text, and the answer. Provenance belongs in `images/PROVENANCE.md`.
- Do not place an image in the syllabus coverage table, the cover-and-recall block, or the past paper evidence table. Check that each path resolves from the unit folder and that the labels are legible at the size shown.

### 5. Never refer to past exam questions in the body of the recap

The body of the recap must contain:

- no paper dates or sittings ("March 2024", "across five papers")
- no question numbers, in headings or anywhere else ("Q17(a)", "the November 2025 Q12")
- no "asked twice", "most repeated", "highest-value", or "worth knowing" framing
- no commentary about which questions were paired, which command words were used, or how the marks were distributed

The evidence table at the bottom is the one deliberate exception, and it is an appendix rather than part of the material.

**Where this bites hardest:** section headings. A heading such as "The five uncapping methods (March 2024 Q11(a))" becomes "The five uncapping methods". Self-test questions keep their mark allocations but lose the citation, so they read "Describe the signs of pesticide poisoning in an apiary. (6 marks)" or "Explain why a turbulent boundary layer resists separation. (6 marks)".

Choosing the self-test questions **is** where knowledge of past papers earns its keep: pick questions the examiner has actually asked, because they are reliable proxies for the real thing. Keep that judgement out of the document itself, since it must not read as exam-weighted, but say in your reply, briefly, that self-test coverage is weighted toward what has actually been examined, so the user knows not to treat it as a representative sample of the whole item.

### 6. Save the file

Write to the profile's `output_folder` for the unit. Naming convention, which the user relies on to find these later:

```
<prefix>_<SectionLetter>_<Topic>_recap.md
```

Where a unit has been split into lettered blocks, use the block letter, for example `Mod3_A_Foulbrood_recap.md` or `FM2_A_Pipe_Flow_recap.md`. For a topic not yet assigned a block letter, omit the letter. Use underscores between words and Title Case for the topic.

If the recap already exists, the user may have edited it by hand. Do not overwrite it. Ask whether to edit it in place, keeping their changes, or to save a new file under another name.

### 7. Language and style

British English throughout, including scientific and common names. Use the Oxford comma in lists. Never use en dashes or em dashes, and do not use semicolons in place of them: use commas, colons, parentheses, or full stops. Italicise scientific binomials in markdown. Use "syllabus item" or the profile's `item_label` for the numbered entries, and give the numbers.

### 8. Check the output before handing back

Run both checks, and fix what they find before you hand back.

**Machine check.** Run the checker on the saved file, passing every notes file the recap drew on as a source:

```bash
python3 -B ~/.claude/skills/exam-revision-review/scripts/check_revision_output.py --type recap <recap.md> \
  --profile <repo>/Revision-Subject-Profile.md --source <notes1.md> --source <notes2.md>
```

Exit 0 means no errors. Exit 1 means errors: fix each one and run it again until it exits 0. Exit 2 means the command or a file was wrong, which is not a pass. Read every warning: a value that "appears in none of the source files" is either a fact the notes do not teach (remove it, or add it to the notes after checking it against a primary source) or a harmless number such as a count of rows. If `python3` is unavailable, say the machine check did not run and carry out its checks by hand. The checker tests form, not truth, so a pass is not a sign that the content is right.

**Self-review against the brief.** Re-read the finished recap as the learner would, and answer each question with evidence:

1. Does every row of the coverage table point to a section that actually answers that syllabus item, at the depth its verb asks for?
2. Pick the five most important figures in the notes. Does each appear in the recap with the same value?
3. Does every self-test model answer agree with the body of the recap?
4. Is there any word, example, source, or context from a different subject? (Search for anything the profile's subject would not use.)
5. Would a learner who covers the answers be able to tell, question by question, whether they know the block?

**Report in your reply:** the checker's result (errors and any warnings you left, with the reason), your answers to the five questions, and anything you fixed because of them.

## Quality checklist before finishing

- The subject profile was read, and nothing from another subject appears in the recap.
- Every subsection maps to a named syllabus item number.
- The document opens with the title and then the syllabus coverage table, with nothing else before it.
- The coverage table has the items, the requirements, and where each is covered, and holds no information absent from the body.
- A cover-and-recall block follows the coverage table.
- The body is tables, lists, and skeletons, and any narrative is short and earns its place.
- The past paper evidence table, where the subject has past papers, is at the bottom with no commentary.
- Time-sensitive facts are covered by one currency line dated no later than the earliest notes file used, with no "volatile" or "re-check before the exam" wording.
- Every live fact is verified against a primary source where reachable, or marked **unverified** in the prose.
- Where sources disagree, the authority's answer is taught as the answer.
- Lists are numbered where the count matters, and numbers appear in bold.
- Discriminators between look-alikes are in tables.
- Self-test questions and model answers are present, in `<details>` blocks, with mark allocations.
- Content diagrams are labelled, self-test diagrams are unlabelled, and any lettered legend appears in the answer.
- Every image comes from the profile's official sources, fits the size limit, resolves from the unit folder, and is recorded in `images/PROVENANCE.md`.
- A "Take away" section is present.
- No paper dates, question numbers, or exam-weighting language anywhere in the body.
- The checker exits 0, and the self-review answers are in the reply.

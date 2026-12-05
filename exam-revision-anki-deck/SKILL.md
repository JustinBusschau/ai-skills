---
name: exam-revision-anki-deck
description: Convert a revision recap, or the notes for a named exam section, into an Anki deck in TSV format for any examination (for example a BBKA beekeeping module, a fluid dynamics unit, an astrophysics paper, or a carpentry qualification), using single-point questions only, including "name one ..." cards but no list, enumeration, or essay-assembly cards, with single-point cards from lettered official diagrams where relevant. Use when the user asks for an Anki deck, flashcards, or a revision deck for a module, unit, or topic, wants a recap turned into cards, asks for a TSV to import into Anki, or wants a deck built from a saved recap file such as Mod3_B_Invasive_Species_recap.md. Also use when the user wants a deck for a section named directly, for example "make me cards on chalkbrood", "Anki cards for honey constituents", or "flashcards on boundary layers".
---

## When to use

Use this skill whenever the user wants revision material in a form they can drill, rather than read. That covers:

- "make me an Anki deck", "build me flashcards", "turn this into cards"
- "Anki cards for X", "make a deck on X"
- "I have a recap file, make a deck from it"
- "I need a TSV to import"

This skill is deliberately separate from `exam-revision-review`. The recap is read once, and the deck is reviewed daily for weeks. The user will often want to regenerate the cards without regenerating the recap.

## The subject profile

Everything specific to one subject comes from `Revision-Subject-Profile.md` at the root of the study repository, including the deck name (`anki_deck_name`) and the tag prefix (`file_prefix`). Read it first, and follow "The subject profile" and "Study-repository standards" sections of `~/.claude/skills/exam-revision-review/SKILL.md`, which say what to do when the profile or a standard is missing. Never carry vocabulary, examples, sources, or context from one subject into another. The examples in this skill come from several subjects to show shape, not content.

`<prefix>` below means the profile's `file_prefix` with the unit number filled in (for BBKA, `Mod3`), and "the authority" means the profile's `authority`.

## Inputs

Establish which of these you are working from, asking only if it is not already clear from the conversation:

- **An existing recap file.** The normal case. Read the file, and the item notes it was built from, and treat them as the source of truth. Do not re-research the topic. If you believe something in the recap is wrong, check it against a primary source from the profile. If the check confirms the error, write the card with the corrected fact, and tell the user which notes file and recap need the same correction. If you cannot check it, write the card as the source says and raise your doubt in your reply. Never put a remembered fact on a card that its sources do not support.
- **A named topic with no recap.** Say so, and offer the two routes: build the deck from the item notes files that exist for the topic (if any), or write the notes and recap first with `exam-revision-notebook-notes` and `exam-revision-review` (recommended, because cards drilled for weeks should rest on checked material). Do not build cards from memory.
- **A past paper the user wants carded.** Possible, but warn them that cards built from a single paper under-cover the syllabus.

## Card design: single-point questions only

Every card must be answerable with **one point of knowledge**. There are no list cards, no enumeration cards, no "state the four signs" cards, and no essay assembly cards.

Allowed shapes:

- **A single fact.** One name, one number, one date, one causal link, one identification feature, one equation, or one legal or standards reference. This is the default.
- **"Name one ..." cards.** Where an exam answer accepts any one item from a set, ask for one item and give one item as the answer. "Name one uncapping tool" with "A heated uncapping knife" is good, and so is "Name one way to delay boundary layer separation" with "Vortex generators". If two alternative answers are genuinely interchangeable, write one on the back and keep the other as a separate card only if its front can be made distinct.

Not allowed:

- A front containing "list", "state the names of", "give four", "what are the steps", "describe the process", or anything requiring more than one item.
- A back containing a numbered list, a semicolon-separated enumeration, or a paragraph of component facts. One back equals one answer.
- An assembly card that tries to reconstruct a long-answer question. Break that material into many single-point cards instead and leave the shape of the whole answer to the recap and the marp deck.

### Other rules

1. **Never write a card the user can only answer by recognising a pattern.** Use the unit's own vocabulary and, where the papers supply it, the exam's phrasing. A weak front such as "What are the measures to minimise the effects of Asian hornets?" invites recognition. "Name one measure a beekeeper can take to minimise the effects of Asian hornets" asks for one recallable item.
2. **Make hard values unmissable.** Dates, percentages, durations, temperatures, sizes, counts, citations, and section numbers go in the answer in a form the user cannot fudge. Write "21 April 2021", and write "about 5 to 8" rather than "5-8".
3. **One fact per card.** If a source paragraph holds five facts, write five cards. The only exception is a "Name one" prompt, whose answer is still one item.
4. **Do not hint inside the answer.** No "the answer is X because...", no bracketed asides. The back is what the user must produce.
5. **Fronts should be phrased the way the subject phrases things.** Use "state", "name", "give", "define", or "calculate" only where one fact can satisfy them. "State the diagnostic sign" and "Give the critical Reynolds number for pipe flow" work. "List the signs" does not.
6. **No card text may reference a past paper.** No paper dates or sittings, no question numbers, no mark allocations, and no "asked in", "most examinable", or "worth knowing" framing, in either the front or the back. A fact taken from a paper is still a fact. Exam-derived material is carried by the `PastPaper` tag.
7. **The authority wins.** Where the authority and another source disagree on an examinable fact, the card teaches the authority's answer. Never write a card asking the user to choose between versions, and never include a competing answer on the back.
8. **Date what moves.** A time-sensitive fact (the profile lists the kinds) is only as current as the source it came from. Tag its card `Current_YYYY_MM_DD` with the currency date of that source (the recap's or the notes file's currency line), not the date you write the deck. Do not tag or describe such facts as `Volatile` or "to re-check before the exam".

## Diagram cards

Images are available in free Anki. At the time of writing, Anki Desktop for Windows, macOS, and Linux, AnkiWeb, and AnkiDroid all support images in cards. The only paid official client is AnkiMobile for iPhone and iPad, and it supports images too. The constraint is the text import format, not the price.

Use diagrams only from the profile's `official_image_sources` (for BBKA, the official past papers), and only where the parts are marked with letters such as A, B, C, and so on. Do not use labelled diagrams, photographs, generic web images, anything from `images/third-party/`, or generated figures. Keep the source file in the unit's shared `images/` folder with a `_lettered` suffix, following the standards section of `exam-revision-review`.

Each diagram card is still a single-point question:

- Front: the image plus one question about one letter, for example `What is the part labelled B?`, with `<img src="<prefix>_<Figure>_lettered.png">` in the same field.
- Back: one name, for example `Filament`. Never a list of A to K.
- Use a separate card per letter where the whole figure is worth drilling.
- Do not put the legend on the front. Put the names only on the backs, one per card.
- Keep the usual no-paper-reference rule. The `PastPaper` tag marks the provenance type, and the exact paper and question stay in `images/PROVENANCE.md`.

## TSV format

Four tab separated fields per line, one card per line, under four import header lines:

```
#separator:Tab
#html:false
#tags column:3
#deck column:4
Front<TAB>Back<TAB>Tags<TAB><deck name>
```

The header lines are mandatory, because without them Anki ignores the file's structure and the user has to fix the mapping by hand every time:

- `#tags column:3` makes Anki read column 3 as tags.
- `#deck column:4` makes Anki read column 4 as the deck for that note, and **creates the deck if it does not exist**. A plain `#deck:<name>` line only presets the deck if it already exists, and otherwise the cards fall into `Default`.
- `#html:false` keeps plain text as plain text. A deck with any diagram card, or with italics, must change this line to `#html:true`, or Anki will print the tags as text. Keep every other field free of angle brackets and ampersands when using `#html:true`.
- `#separator:Tab` is the default, but stating it removes any doubt.

These file headers require Anki 2.1.54 or later. Check the version where practical. If the user has an older Anki, say that the header lines will be treated as comments and give the manual import settings instead: tab separator, Allow HTML in fields on for a diagram deck, column 3 as tags, column 4 as deck, and the target deck name. Do not promise that Anki will create the deck automatically in that case.

The deck name in column 4 follows the profile's `anki_deck_name` with the unit number filled in (for BBKA, `BBKA Module 3`), one deck per unit, so the user selects a unit to study and filters within it by tag.

Hard requirements, because breaking any of them corrupts the import:

- **Exactly four tab separated fields per line, after the four header lines.**
- **No tab characters inside any field.** Use commas or "or" for internal separation.
- **No newlines inside any field.** Every card is a single line.
- **No empty fields.**
- **No CSV wrapping or surrounding quotes.** Quotes are allowed only inside an HTML tag. A field that begins with a quote can be parsed by Anki as a quoted field.
- **UTF-8, no byte order mark.**
- **No markdown.** Anki does not render it, so asterisks show as stray asterisks. Write `Varroa destructor` or `Navier-Stokes` in plain text. A plain-text deck cannot show italics. If the user wants italic binomials, switch the deck to `#html:true` and wrap each binomial in `<i>` and `</i>`.

The reliable way to author this file is to write it with a single distinctive placeholder character in place of the tabs, for example `@`, including the header lines and the deck column. Before converting, confirm the placeholder does not already appear in the content (`grep -c '@' deck.tsv` should print `0`, and if it does not, choose another character), then convert:

```bash
tr '@' '\t' < deck.tsv > <scratch folder>/deck.tsv && mv <scratch folder>/deck.tsv deck.tsv
```

### Media for diagram cards

A text import does not carry the image files with it, so the media must be in place before the user imports the TSV.

1. Copy every referenced `_lettered` file from the unit's `images/` folder into the Anki profile's media folder, flat and with the exact filename. On macOS this is normally `~/Library/Application Support/Anki2/<profile>/collection.media/`. Do not create subfolders there.
2. Each Front field holds `<img src="filename.png">` with the plain filename only, never a path.
3. If the user has confirmed the profile path, you may copy the files there on their behalf, and then list the folder to confirm each file arrived. Otherwise give them the path and the exact list of files. Never guess the profile name.
4. After import, ask the user to run Tools, Check Media, and open a sample card. Report any missing files in the handback.

## Tagging

Tags are space separated, giving a hierarchy the user can filter on later. Base every card on the unit prefix and the topic block, for example:

```
Mod3 Invasive AsianHornet
Mod3 Invasive Legislation
Mod3 PastPaper
FM2 PipeFlow BoundaryLayer
FM2 PipeFlow Losses
```

Conventions worth keeping stable across every deck the user builds:

- Unit prefix first (`Mod3`, `FM2`), so the whole unit can be selected.
- Topic block second, as one token (`AsianHornet`, not `Asian Hornet`, so it stays a single tag).
- Add `PastPaper` to any card built from a real past paper question. Existing decks keep their tags when card text is edited, so never remove a `PastPaper` tag as part of a text cleanup.
- Add `Current_YYYY_MM_DD` to any card holding a time-sensitive fact, dated to its source as rule 8 says.

## Card count

A useful rule of thumb: 200 to 300 cards per unit by exam day, and roughly 80 to 130 for a single syllabus section. Below about 60 for a full section the deck is probably under-covering, and above 150 it is probably making cards out of prose. Because lists have been replaced by single-point cards, a block may need more cards than before. If a topic is genuinely enormous, say so and offer to split the deck.

## Saving

Save to the profile's `output_folder` for the unit, next to the recap it came from, taking the recap's stem plus `_anki`:

```
<prefix>_<SectionLetter>_<Topic>_anki.tsv
```

For example `Mod3_B_Invasive_Species_recap.md` produces `Mod3_B_Invasive_Species_anki.tsv`. For a topic with no block letter, omit the letter.

If the deck already exists, the user may have edited it by hand or already imported it. Do not overwrite it. Ask whether to update it in place (keeping existing fronts unchanged where possible, so Anki matches them to the notes already imported) or to save a new file under another name.

## Check the output before handing back

**Machine check.** Run the checker, passing the recap and notes files as sources:

```bash
python3 -B ~/.claude/skills/exam-revision-review/scripts/check_revision_output.py --type anki <deck.tsv> \
  --profile <repo>/Revision-Subject-Profile.md --source <recap.md> [--source <notes.md> ...] [--images-dir <dir>]
```

It checks the header lines, four non-empty fields per row, the byte order mark, `#html` against images, markdown asterisks, list fronts and list backs, duplicate fronts, the deck name against the profile, image files and provenance, currency tags against the sources, and terms from other subjects. Exit 0 means no errors. Exit 1 means errors: fix each one and run it again until it exits 0. Exit 2 means the command or a file was wrong, which is not a pass. A warning that a value "appears in none of the source files" means a card states a number its sources do not: fix the card. Report any intentional "Name one" duplicates it lists. If `python3` is unavailable, say so and run these by hand instead:

```bash
grep -v '^#' deck.tsv | awk -F'\t' 'NF != 4 || $1 == "" || $2 == "" || $3 == "" || $4 == "" { print NR ": " $0 }'
grep -v '^#' deck.tsv | cut -f1 | sort | uniq -d
head -c 3 deck.tsv | od -An -tx1
```

**Self-review against the brief.** Pick ten cards at random (for example with `grep -v '^#' deck.tsv | sort -R | head -10`) and answer each question with evidence:

1. Can each card be answered with exactly one point, without recognising a pattern in the front?
2. Does each back match its source word for word on any value?
3. How many cards does each syllabus item in the block have (count by tag)? Name any item with none.
4. Is the card count proportionate to the section?
5. Is there any word, example, source, or context from a different subject?

## Hand back

In your reply, give the user:

- The file path and the card count.
- The deck name the cards will land in, and the fact that Anki 2.1.54 and later creates it on import, or the manual import settings if the user's Anki is older.
- The tag breakdown, so they can see the coverage.
- If the deck contains diagram cards, the exact media files to place in `collection.media`, the profile path used or supplied, and the reminder to run Tools, Check Media after import.
- Any time-sensitive cards, called out by `Current_YYYY_MM_DD` tag, with the date those facts are current at.
- Any intentional duplicate "Name one" fronts.
- Any correction you made to the recap's facts, with the files that need the same correction.
- The checker's result and your answers to the self-review questions.

## Language and style

British English, Oxford commas, and no en dashes or em dashes, even inside card text, since the cards are read aloud from a phone. Write dates, numbers, and lists the way a marker would expect to read them, but never put a list on a card back.

## Quality checklist before finishing

- The subject profile was read, and nothing from another subject appears on any card.
- Every card is a single-point question: one fact, or a "Name one ..." question with one answer on the back.
- No list cards, enumeration cards, essay assembly cards, or numbered backs.
- The four import header lines are present, and Anki 2.1.54 or later has been confirmed or the manual-import fallback given.
- Column 4 holds the profile's deck name on every row.
- Every card is tagged with the unit prefix and topic block, exam-derived cards are tagged `PastPaper`, and time-sensitive cards carry a `Current_YYYY_MM_DD` tag dated to their source.
- No card text cites a paper, a sitting, a question number, or a mark allocation.
- Any diagram cards use official lettered figures, one letter per card, with one name on the back, `#html:true`, and every media file present and recorded in `PROVENANCE.md`.
- Where sources disagree, the authority's answer is the one on the card, and no card rests on memory alone.
- Card count is proportionate to the size of the syllabus section.
- The checker exits 0, and the self-review answers are in the reply.

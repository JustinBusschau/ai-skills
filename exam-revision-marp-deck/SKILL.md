---
name: exam-revision-marp-deck
description: Build a personal-branded Marp deck from a BBKA revision recap, for a study group where each participant owns a different section and presents it, with generous use of relevant images, diagrams, and linked video thumbnails. Use when asked for slides, a presentation, a talk, a study-group deck or a walkthrough of a BBKA module block such as Mod3_B_Invasive_Species_recap.md, or when asked to cover the most important areas of a recap in slide form. Uses the hmsd-marp-deck skill with its logo-free personal brand.
---

## When to use

Use this skill when revision material needs to be presented rather than read. The intended setting is a study group: each participant takes a different syllabus block, prepares a deck from its recap, and walks the others through it. The deck is a prompt for discussion and recall, not a replacement for the notes or the recap.

This is the fifth of five revision outputs. The others are `exam-revision-notebook-notes` (narrative notes), `exam-revision-revision-notes` (condensed facts and traps), `exam-revision-review` (the recap this skill reads) and `exam-revision-anki-deck` (single-point cards). Read `Revision-Output-Standard.md` in the study-plan repository before a batch.

## Inputs and fixed choices

- **A recap file is the normal input.** Read it in full for coverage, currency, synthesis and discussion prompts, then read the matching `Mod<n>_Item_<x>_revision-notes.md` files for item teaching detail, as described below. Do not re-research the topic or add facts that are absent from both the recap and those revision-notes sheets.
- **A named topic with no recap.** Run `exam-revision-review` first to produce one, then continue as below.
- **A missing revision-notes sheet.** For any covered item without a `Mod<n>_Item_<x>_revision-notes.md` file, run `exam-revision-revision-notes` for it first. That skill works from the item's narrative notes, so if those are missing too, run `exam-revision-notebook-notes` for the item before it. Say in the handback which sheets you had to create.
- **The study-plan standards.** `Revision-Output-Standard.md` and `Revision-Image-Standard.md` live in the study-plan repository. If you cannot find them, ask the user where that repository is. If they are not available at all, do not recreate their rules or templates from memory: build the deck using only images already in the module's `images/` folder and listed in its `PROVENANCE.md`, add no new images or videos, and say so in the handback.
- **Brand and layout are already decided for this skill:** the `personal` brand from `hmsd-marp-deck`, title slide yes, closing slide yes (used for discussion prompts), section separator slides no, location beside the recap, PDF and PNG check required. Do not ask the user to choose these again unless they explicitly ask for a different brand or layout.
- **This skill overrides hmsd's Step 1 questions and Step 3 outline approval for revision decks.** The choices above are fixed, and the handback is the review point rather than an approval pause before writing slides.

Read `~/.claude/skills/hmsd-marp-deck/SKILL.md` and `~/.claude/skills/hmsd-marp-deck/references/layouts.md` before writing slides. Follow their layout, rendering and overflow mechanics, subject to the explicit override above. The personal brand is logo-free by design: no wordmark, no client logo, no invented emblem. Its default palette is honey amber and charcoal on warm cream, with the footer "Study group", and a deck uses those defaults unless it has its own settings. If the user asks for a different palette or footer, apply it to this deck only with `configure_personal_brand.py --deck <deck.md>`, as hmsd-marp-deck's "When the personal brand is chosen" describes. Run it before `new_deck.sh` for a new deck. For an existing deck it restyles the deck itself. Settings are stored beside each deck, so decks in the same module folder never affect each other.

## Audience and depth

The recap is an individual's revision aid; the deck is a teaching aid for a group. Assume that some listeners have not yet worked through the item notes. The deck must therefore carry substantially more exposition than a recap: for each syllabus item it covers, aim for material closer in length and completeness to that item's revision-notes sheet than to a recap paragraph. Use the revision-notes file as the source for item detail, and the recap for coverage, currency, synthesis and discussion prompts.

Do not reproduce the revision-notes headings "Be certain", "Traps" or "Current at", and do not label anything as "what to focus on", "important to remember", "key recall", "know cold" or "Recall:". Turn the facts into teaching prose: a short lead that says what the item is about, then heading bullets that explain the rules, figures, exceptions and common corrections in connected sentences. Keep the figures, dates, legal references, named lists and units exactly as the revision notes give them. Omit anything marked unverified, not certain or still open.

Depth now matters more than a strict 60-minute timing. A block may need more than one session; record that in the handback rather than cutting the item explanations to make the clock fit. Do not stop for hmsd's outline approval step: the handback is the review point for this skill.

## What to put in the deck

**Titles stand on their own.** Readers flip through a deck rather than reading the titles in order, so write each title to make sense to someone who lands on that slide cold. Name the subject outright (the pest, disease, process, or law) and avoid words that point back to an earlier slide, such as "this", "these", or "the next stage". Test each title by reading it alone, out of order. This applies on top of the `hmsd-marp-deck` title rules, to the map, content, figures and dates, and synthesis slides: a map slide titled "Block map" fails, while "Module 3 invasive species items and where the deck covers each one" passes. The title slide and the discussion slide keep short forms. Treat the study group as a specialist audience: standard beekeeping abbreviations such as AFB, EFB, and NBU can stay as they are, but spell out anything less common.

Use this shape, adapting counts to the size of the block:

1. **Title slide.** Block name, module, syllabus item range, and a one-line purpose.
2. **Map slide.** A table mapping the syllabus items in the coverage table to the deck sections, with a short lead explaining the span of the block.
3. **Content slides, one or more per syllabus item.** Work through every item in the block's coverage table, in order. Build the content from the matching `Mod<n>_Item_<x>_revision-notes.md` file: use its "Be certain" bullets, tables and prose as the teaching body, and turn the "Traps" corrections into positive explanatory bullets. Split an item across several slides when it needs them; add "(1/2)", "(2/2)" and so on to the title. Use up to eight heading bullets per slide, each with a one- or two-sentence explanation. Never shrink the type to fit more in.
4. **Discriminator material where the block has look-alikes.** Small hive beetle against wax moth, *Tropilaelaps* against *Varroa*, *Vespa velutina* against *Vespa crabro*, *Nosema ceranae* against *Nosema apis*, and so on. Present it as part of the relevant item slides rather than a separate terse comparison slide.
5. **Figures and dates slide.** Values from the block, grouped by topic, each attached to the step or criterion it belongs to, with units. Do not title it as a list of things to know.
6. **Synthesis slide.** A short slide that shows how the items in the block connect, so a newcomer can see how the block hangs together. Use only connections that the recap or the revision-notes sheets state (for example, one pest's controls that also apply to another, or a law that governs a disease covered earlier), and never invent a link to make the slide work. Do not rebuild the recap's "take away" section here, and do not call the slide "Take away" or two things to remember.
7. **Currency line.** If the recap or any revision-notes sheet the deck draws on carries a currency line, put one currency line on the map slide: "Time-sensitive facts in this deck are current at <date>.", using the earliest date among those sources, because the deck is only as current as its oldest source. Never present time-sensitive facts as permanent, and never write "volatile" or "re-check before the exam".
8. **Discussion slide in place of a corporate closing slide.** Three or four questions the presenter can ask the group, drawn from the recap's cover-and-recall block or self-test questions. Keep mark allocations out of the slides; these are discussion prompts, not an exam.

Depth follows the source material: a dense block may need 20 or more slides, and that is acceptable. Check every slide for overflow with `render.sh --png --pdf` and split any slide that fails.

## Visual material

Read `Revision-Image-Standard.md` in the study-plan repository before creating or editing any file that carries visual material, creating the module's `images/` folder and `PROVENANCE.md` from that standard's template if they are missing. The `images/` folder holds official BBKA or NBU material only, because the other revision skills reuse it as official. Save every third-party image, including every video thumbnail, in `images/third-party/` instead, and record it in the same `PROVENANCE.md` with its source and reuse terms. This is the one output where the user wants generous imagery: a relevant picture or diagram on most content slides is welcome, and a short video can be included where it explains something better than text. The user will review the deck and ask for items to be added, removed or swapped, so do not check every image or video with them first. List everything you add in the handback instead.

Sources, in order of preference:

1. Official BBKA or NBU diagrams from the repository's past papers, syllabus, guidance and leaflets, or from bbka.org.uk and nationalbeeunit.com. Reuse the same files in the module's shared `images/` folder as the notes and recap.
2. Official BBKA or NBU videos.
3. Credible third-party equipment photographs, bee and plant images and videos where they genuinely help the audience and no official image exists. Save these images in `images/third-party/`. "Credible" means an identifiable publisher with subject expertise, not a generic image-search result. Before using one, confirm that its terms allow reuse for the intended study-group distribution. A visible credit is not a licence. Give the source in the caption or a `.sources` block. If reuse rights cannot be confirmed, leave the item out and say so in the handback.

Never use AI-generated or unsourced examinable diagrams, specimens, photographs of disease signs or videos, and never let an image carry a fact that contradicts the revision-notes sheets or the recap. If a source or its reuse rights cannot be verified, leave it out and say so in the handback. Keep paper dates, sittings and question numbers out of captions and alt text, and record the source in `images/PROVENANCE.md`.

**Images.** Use the existing `.fig` and `.cols` layouts. The deck sits beside the recap in the module folder, so the path into the shared image folder is the same as in the Markdown outputs:

```markdown
<div class="cols left-narrow">
<div class="fig">

<img src="images/Mod3_Bee_Anatomy_labelled.png" alt="Labelled external anatomy of a worker honey bee">

<div class="caption">External anatomy of a worker bee.</div>

</div>
<div>

- **Heading**<br>One or two teaching sentences.

</div>
</div>
```

Use `.fig short` for a wide image that must sit above bullets. Images count towards slide height, so split the slide rather than shrinking type. The overflow check in `render.sh` reports any image whose file is missing (exit 5), so fix the path and re-render until it passes. Check the rendered previews for legibility and for overlap with the footer.

**Video.** Show every video as its thumbnail image, linked to the video's public web address. In the PDF, which is the version the group receives, clicking the thumbnail opens the video in the YouTube app or the browser, depending on the viewer's device. The link works the same way in the HTML. Never embed a player with `<iframe>`: in the PDF and in the HTML file opened directly, it shows a YouTube error panel instead of the video. Never link to a local video file either: in the PDF, the link becomes a path on your own computer, which is dead for everyone else and shows your folder layout.

```markdown
<div class="fig">

<a href="https://www.youtube.com/watch?v=VIDEO_ID"><img src="images/third-party/Mod3_Video_VIDEO_ID_thumb.jpg" alt="Thumbnail of the video: short description of what it shows"></a>

<div class="caption">Watch: [video title], [publisher]. https://www.youtube.com/watch?v=VIDEO_ID</div>

</div>
```

Take the thumbnail from YouTube's own image for that video (`https://i.ytimg.com/vi/VIDEO_ID/hqdefault.jpg`), save it in `images/third-party/`, and check the download before using it. The request must return HTTP status 200 and the image must be 480 by 360 pixels (on macOS, `sips -g pixelWidth -g pixelHeight <file>` shows the size). A mistyped or removed video returns status 404 with a small grey placeholder image, which is still a valid image file, so checking only that the file opens is not enough. Use a thumbnail only for a video whose reuse terms you have confirmed (see the source rules above): the thumbnail is the publisher's image and is used only as a link to their video. Record the thumbnail in `PROVENANCE.md` with the video's address. Keep the full address in the caption, so a printed copy still tells the reader where to find the video.

Prefer official BBKA or NBU videos. Keep each clip short and state in the speaker notes what the audience should notice while watching.

### Callout boxes

A `.note` callout summarises the slide it sits on, not the block as a whole. Take the wording from that item's own revision-notes material or from the recap section for the shared slides, and write it as a plain sentence with no `**Recall:**` or similar label. Never copy points from the recap's "take away" section onto several slides, and never repeat a callout across consecutive slides. Each callout must be one complete sentence, under about 180 characters, with no ellipsis. If a draft has to be cut, choose a shorter sentence from the same source rather than truncating a long one. The figures slide can have its own short callout about units, and the discussion slide uses a presenter tip.

## Exclusions

- No past-paper references, paper dates, question numbers, mark allocations or "most examinable" framing. The evidence table at the bottom of the recap is not deck material.
- No facts absent from the item's revision-notes file or the recap.
- No "to confirm" notes in speaker notes or on slides. If a source marks something unverified, not certain or still open, leave it out of the deck.
- No source-path chatter in speaker notes. Speaker notes are for the presenter's spoken cues only.
- No corporate footer or logo because of an organisation named in the material. This skill always uses personal branding.

## Saving

Save beside the recap as:

```
Mod<n>_<SectionLetter>_<Topic>_marp.md
```

For example, `Mod3_B_Invasive_Species_recap.md` produces `Mod3_B_Invasive_Species_marp.md`. Leave the generated HTML and PDF beside it. Delete the `.preview/` folder after the visual check, but keep `.render-manifest` for later re-renders.

If the deck already exists, the user may have edited it by hand since it was made. Never delete or regenerate it without asking. Ask whether to update the existing deck in place (edit its slides, keeping the user's changes) or to save a new deck under another name. `new_deck.sh` refuses to start a deck over an existing file (exit 4): handle that as hmsd-marp-deck's Step 5 describes, and use `--restyle` only to change the deck's stylesheet or brand settings.

## Hand back

- Deck, HTML and PDF paths.
- Slide count and the syllabus items covered.
- Brand confirmation: personal and logo-free, with the palette, footer, and any decorative image the deck actually uses, as `configure_personal_brand.py --deck <deck.md> --show` prints them.
- A list of every image and video added, with its source and the slide it appears on, so the user can ask for swaps or removals.
- The sharing warning: "Only share the PDF. The HTML contains the speaker notes, and its layout depends on the viewer's fonts, so the PDF is the only fixed version. Clicking a video thumbnail in the PDF opens the video."
- Anything omitted from the recap because of space, and any slide that could not be checked.

## Quality checklist

- Item detail comes from the matching revision-notes sheet; coverage, currency, synthesis and discussion come from the recap.
- Personal brand applied through `new_deck.sh personal`, with no logo assets beside the deck. Any palette or footer change was made with `configure_personal_brand.py --deck` for this deck only, and the handback reports what `--show` prints.
- Title, map, one or more content slides per covered item, figures and dates, synthesis and discussion slides present where relevant.
- Item explanations are closer to revision-notes length than to recap length, with heading bullets that carry connected teaching sentences.
- No "what to focus on", "important to remember", "key recall", "know cold" or "Recall:" labels anywhere on slides.
- Every callout is an unlabelled complete sentence drawn from the slide's own source material, with no repeated callout and no ellipsis.
- One currency line on the map slide, dated to the earliest currency date among the recap and the sheets used, with no volatile framing.
- Every image and video is official BBKA or NBU material, or comes from a credible source whose reuse rights were confirmed, with no generated or unsourced examinable diagram.
- The module's `images/` folder and `PROVENANCE.md` exist. Third-party images and all video thumbnails are in `images/third-party/`. The overflow check reported no missing image. Every video is a linked thumbnail pointing at a public web address, with no `<iframe>` and no link to a local file, and every image and video is listed in the handback.
- No past-paper references or mark allocations.
- Overflow check passed; previews inspected and then deleted.
- British English, Oxford comma, no en dashes or em dashes.

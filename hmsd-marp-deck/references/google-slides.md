# Exporting a Marp deck to Google Slides

Marp is quick for drafting locally, but teams review and clients receive
Google Slides decks. This export rebuilds Marp slides inside an existing
Google Slides deck with native elements: text boxes, tables, callouts, and
diagrams drawn as shapes, connectors, and text in the deck's theme colours.
A designer can then restyle everything inline, which an image would not allow.

Contents:

1. What the export does, and what it leaves alone
2. Before you start
3. Step 1: Build the deck profile (once per Google deck)
4. Step 2: Generate and check the requests
5. Step 3: Send the batches
6. Step 4: Speaker notes (after every export)
7. Step 5: Check every slide by eye
8. Step 6: Hand back
9. Exporting again
10. Profile fields
11. Facts about the Slides API that shape the design

All scripts are in `scripts/gslides/`. They write Slides API request lists as
JSON and never call the API themselves: you send the lists through the Google
Slides connector (`update_presentation`), and read the deck with
`read_presentation`, `read_slide_page`, and `read_slide_page_thumbnail`.

## 1. What the export does, and what it leaves alone

- It **adds** slides after a slide the user names. It never deletes, moves,
  or edits a slide it did not create. `check_requests.py` refuses any batch
  that would, so treat a refusal as a bug to fix, never as something to work
  around.
- It copies the deck's own **model slide** (one ordinary content slide the
  user picks) for every new slide, so footers, slide numbers, logos, and the
  title style come from the deck itself. Tables reuse the model slide's
  table, which keeps the deck's own header colours and cell padding.
- Section dividers, separators, and any title or closing slide copy the
  deck's own **divider slide**, if the profile names one.
- Title and closing slides are skipped unless the user asks for them, because
  the Google deck normally has its own cover. Ask for each separately: "the
  title slide" does not mean the closing slide too.
- **Speaker notes stay out by default.** Marp notes often hold internal source
  paths and "to confirm" markers, and the Google deck is shared more widely.
  When the user asks for them, the notes step adds them, and holds back any
  note that looks internal until the user confirms it. Every copied slide
  also inherits the model slide's own notes, so the notes step always runs to
  clear those (see Step 4).
- It **never edits the user's Marp source without asking.** When a warning
  needs a change there (a title too long for one line, a slide that will not
  fit), propose the new wording and wait for a yes before changing the file.
- **Diagrams** are redrawn natively when they are Mermaid flowcharts, Mermaid
  sequence diagrams, or SVGs made by the print-diagram skill. Any other
  Mermaid type, and every PNG or JPEG, becomes a labelled grey placeholder for
  the user to fill by hand. Images are not uploaded, because the Slides API
  only accepts images from a public web address and the figures are usually
  confidential.

## 2. Before you start

Ask, in one `AskUserQuestion` call, for anything the request did not say:

- the Google Slides link of the target deck,
- the slide to insert after (its number as the user sees it, or its title),
- which Marp slides to export (default: every slide except title and closing),
- whether they want their speaker notes copied (default: no),
- whether the deck's "page N" references should be renumbered to match where
  the slides will land (the converter's `--page-offset`).

Then confirm you can read the deck with `read_presentation` (fields `title`
and `slides.objectId`). If the connector reports no access, stop and tell the
user how to connect it. Do not try another route.

Render the Marp deck first (`render.sh <deck.md>`), so every Mermaid
flowchart has an up-to-date SVG beside its `.mmd`. The flowchart converter
reads node positions from that SVG.

## 3. Step 1: Build the deck profile (once per Google deck)

The profile is a small JSON file saved beside the Marp deck as
`<deck name>.gslides.json`. It records what the scripts need to know about the
Google deck. Build it from narrow reads, and never fetch a whole presentation
unmasked, because decks are large.

1. `read_presentation` with fields
   `pageSize`, `slides(objectId,slideProperties.layoutObjectId)`,
   `layouts(objectId,layoutProperties.displayName)`, and
   `masters(pageProperties.colorScheme)`.
   Note the page size, the zero-based index of the slide to insert after
   (`insert_index`) and its ID, and the theme colours.
2. Pick the **model slide**: an ordinary content slide with a title and,
   ideally, a table. Show the user its number and title and ask them to
   confirm it, because its look is copied onto every exported slide. Read it
   with `read_slide_page` and fields
   `pageElements(objectId,size,transform,shape(shapeType,placeholder.type,text.textElements.textRun(content,style(fontFamily,fontSize,bold,foregroundColor))),table(rows,columns))`.
   From that:
   - `index`: the slide's zero-based position in the deck,
   - `element_ids`: every element on the slide,
   - `title_id`: the title's text box, and `title_box_emu` and `title_style`
     from its position, size, and text style,
   - `table_id`, `rows`, and `columns`, if it has a table, and
     `header_text_colour`: the theme colour of its header row's text, read
     with the field
     `pageElements(table.tableRows.tableCells.text.textElements.textRun.style.foregroundColor)`.
     Clearing and refilling a cell can lose that colour, so the converter
     applies it to every header cell,
   - `keep_ids`: elements that belong on every slide, such as the slide
     number placeholder (anything with `placeholder.type` `SLIDE_NUMBER`),
   - `content_box_emu`: the area below the title and above the footer,
   - `body_style`: the font, size, and colour of its body text.
   An element's real size is its `size` times its `transform` scale.
3. Pick the **divider slide**, if the deck has section dividers, and read it
   the same way for `index`, `title_id`, `element_ids`, and `delete_ids`
   (text that should not be copied). If it has a subtitle, name it as
   `subtitle_id` too, and list it in `delete_ids`: it then takes the Marp
   slide's supporting line (`.sub`, `.meta`, or `.kicker`) when there is one,
   and is deleted when there is not.
4. Choose **colours** from the theme for each role in "Profile fields". Use
   theme names (such as `ACCENT2`) rather than hex values wherever the theme
   has a suitable colour, so a designer can restyle by changing the theme.
   Pale tints suit fills, and the darkest colour suits lines and text.
5. Choose an `id_prefix` of two to eight letters that no object in the deck
   starts with. Use a new prefix for each export, so IDs never collide.

The converter validates the profile and names any problem. Fix it there
rather than editing generated batches.

## 4. Step 2: Generate and check the requests

```bash
python3 -I <skill-dir>/scripts/gslides/marp_to_slides.py <deck.md> \
  --profile <deck>.gslides.json --out <scratch>/gslides-out [--slides 3-12] [--page-offset N]
python3 -I <skill-dir>/scripts/gslides/check_requests.py <scratch>/gslides-out --profile <deck>.gslides.json
```

Write the output to your scratchpad, not beside the deck: the batches are
throwaway. Read every warning the converter prints (they are also in
`manifest.json`, slide by slide) and act on them before sending:

- **Title wraps onto a second line**: leave it. Titles keep one size across
  the deck, and whether a title may wrap is the user's call. Mention it in
  the hand back with a shorter wording they could choose, and change nothing.
  Never shrink a title to fit.
- **Content needs more room than the slide has**: propose how to split the
  slide or what to cut, and change the Marp source once the user agrees.
- **Placeholder for a figure**: tell the user which figure to insert by hand.
- **Diagram text raised to the minimum**: give the diagram more width (for
  example a `fig` block on its own slide) if labels will crowd.

Change the Marp source (with the user's agreement), not the generated JSON, so
the two decks stay in step. Only send once `check_requests.py` prints OK.

Add `--include-title` or `--include-closing` only for the slides the user
asked for.

## 5. Step 3: Send the batches

Tell the user, before sending, how many slides will be added and after which
slide. Then read the deck's current `revisionId` (`read_presentation` with
field `revisionId`) and send each `batch-NN.json` in order with
`update_presentation`, passing the file's array unchanged as `requests`.

Guard every batch with `writeControl: {"requiredRevisionId": <revision>}`.
Slides then refuses the batch if anyone changed the deck since you read it,
so a colleague's edit can never shift the slides you meant to insert after.
Read the revision again just before each batch, because the connector's reply
may not include the new one, and the deck may change between batches. If a batch
is refused for a revision mismatch, stop: re-read the deck, rebuild the
profile's `insert_index` and slide indexes, generate again, and ask the user
before retrying.

Batches of more than about 60 requests are best sent by a subagent, so the
JSON does not fill this conversation. Brief it with the presentation ID, the
starting revision ID, the file paths in order, and these rules: send each
file's array exactly as it is, one call per file, in order, guarding each with
the revision rule above. Stop at the first error and report its exact text,
and make no other change. Wait for its report before going on.

Each batch either applies completely or not at all. If a later batch fails,
the earlier ones have already added slides. Report which slides exist (their
IDs are in `manifest.json`) and ask the user whether to remove them before
trying again. Do not remove them unasked.

## 6. Step 4: Speaker notes (after every export)

A copied slide carries the model or divider slide's own notes, which can be
another client's or another team's text. So after every export, clear them,
and add the user's notes only if they asked.

1. Read each new slide's notes ID with `read_slide_page` and the field
   `slideProperties.notesPage.notesProperties.speakerNotesObjectId`, and save
   them as `{slide_id: notes_id}` in a scratch `notes-ids.json`.
2. If the user asked for their notes, list them with their warnings:

   ```bash
   python3 -I <skill-dir>/scripts/gslides/notes_to_slides.py <deck.md> \
     --manifest <scratch>/gslides-out/manifest.json --notes-ids <scratch>/notes-ids.json --list
   ```

   Show the user every note with a warning (it says "internal", is still to
   be confirmed, limits who may see it, names a file or path, or cites an
   internal source), and ask which of those to include. Notes with no warning
   go in as asked.
3. Write the batch. Without `--include` it only clears inherited notes. With
   it, it also adds the notes of the Marp slides listed (or `all`):

   ```bash
   python3 -I <skill-dir>/scripts/gslides/notes_to_slides.py <deck.md> \
     --manifest <scratch>/gslides-out/manifest.json --notes-ids <scratch>/notes-ids.json \
     --out <scratch>/gslides-notes [--include 2,4]
   python3 -I <skill-dir>/scripts/gslides/check_requests.py <scratch>/gslides-notes \
     --profile <deck>.gslides.json --notes-ids <scratch>/notes-ids.json
   ```

4. Send it with the same revision guard as the slide batches.

## 7. Step 5: Check every slide by eye

The scripts estimate text sizes, and the rendered slide is the truth. For each
new slide, call `read_slide_page_thumbnail` (size `MEDIUM`), download the
image with `curl` into a fresh scratch folder, and combine them four at a time:

```bash
python3 -I <skill-dir>/scripts/gslides/contact_sheet.py <scratch>/sheet1.png <scratch>/t1.png <scratch>/t2.png ...
```

`contact_sheet.py` needs Pillow, so install it in a scratch virtual environment
if the system Python lacks it. Read each sheet and look for text running past
a box or off the slide, a callout covering a table, table headers whose text
is hard to read against their fill, labels crowding in a diagram, and
anything left empty. Fix what you find with small, targeted
requests (for example `updatePageElementTransform` on one element, or
`replaceAllText` limited to one slide with `pageObjectIds`), and make the same
wording change in the Marp source. Look again after each fix.

Table rows come out taller or shorter than estimated, depending on the model
slide's cell padding. If a closing callout covers the last row, or tables
leave large gaps, set `table_cell_padding_pt` in the profile from what you
see and generate again for later exports.

## 8. Step 6: Hand back

Tell the user:

- where the slides landed (their positions as the user sees them), and that
  nothing outside them was touched,
- every placeholder to fill by hand, with the source file for each,
- any warning still open (a long title, a crowded diagram),
- which speaker notes were added, which were held back and why, and that
  notes inherited from the model slide were cleared,
- whether the title and closing slides were included,
- where the profile is saved, so the next export needs no questions.

## 9. Exporting again

To refresh slides after the Marp deck changes, first list the slides the
earlier export created (their IDs start with the earlier prefix and are in its
`manifest.json`). Ask the user whether to delete them, and delete only those,
only after a clear yes. Then export with a new `id_prefix`.

## 10. Profile fields

| Field | Meaning |
|---|---|
| `presentation_id` | The ID from the deck's link |
| `page_size_emu` | `[width, height]` from `pageSize` |
| `insert_after_slide_id`, `insert_index` | The slide to insert after, and its zero-based index |
| `id_prefix` | Two to eight letters. Every created ID starts with it and an underscore |
| `content_layout_id` | A layout for new slides, needed only when there is no model slide |
| `content_layout_placeholders` | Only without a model slide: `[{"type": "TITLE", "index": 0, "use": "title"}, {"type": "BODY", "index": 1, "use": "delete"}]` |
| `model_slide` | `slide_id`, `index`, `element_ids`, `keep_ids`, and optionally `title_id`, `table_id`, `rows`, `columns`, `header_text_colour` |
| `divider` | `slide_id`, `index`, `title_id`, `element_ids`, `delete_ids`, and optionally `subtitle_id` |
| `title_box_emu`, `title_style` | The title's `[x, y, w, h]`, and `font`, `size_pt`, `bold`, `colour` |
| `content_box_emu`, `body_style` | The content area `[x, y, w, h]`, and the body `font`, `size_pt`, `colour` |
| `min_size_pt` | Smallest sizes allowed: `body`, `table`, `diagram` (defaults 9, 8, 7) |
| `table_cell_padding_pt` | `[x, y]` padding of the model slide's table cells, used to estimate row heights |
| `colours` | Theme names or `#RRGGBB` for `text`, `line`, `outline`, `box`, `zone`, `ext`, `data`, `entry`, `core`, `decision`, `output`, `note_fill`, `fig_fill`, `label_fill`, and, without a model table, `table_header_fill` and `table_header_text` |
| `round_corners` | Draw diagram boxes with rounded corners (default true). Boundaries stay square |
| `char_width_em` | Average character width used to estimate wrapping (default 0.55, suits Arial) |
| `max_requests_per_batch` | Default 200 |

## 11. Facts about the Slides API that shape the design

These were found by testing, and each has a guard in the scripts:

- Object IDs must be 5 to 50 characters. A shorter ID fails the whole batch.
- Shapes and text boxes made through the API have fixed text padding of
  about 7.2pt left and right and 3.6pt top and bottom, and the API cannot
  change it. Where a label will not fit, the scripts lay a text box over the
  shape and group the pair, so they still move together.
- Table cell padding cannot be set either, but it survives copying, so tables
  are made by copying the model slide's table, cutting it to two rows and two
  columns, and inserting rows and columns.
- `deleteText` on an empty table cell fails, so the scripts insert a space
  before clearing a cell.
- Elements cannot be moved between slides, so a slide's table has to be copied
  from a table on the same slide, which is why each table slide starts as a
  copy of the model slide.
- A connector attached to two shapes (`startConnection` and
  `endConnection`) is re-routed by Slides as soon as it is created, and
  follows the shapes when someone moves them. Connection sites on
  rectangles, rounded rectangles, and diamonds are 0 top, 1 left, 2 bottom,
  and 3 right. Other shapes get unattached lines.
- `updateSlidesPosition` needs the listed slides in presentation order, so
  the scripts move one slide at a time. Its target index counts the moved
  slide in its old place, so a copy moving later in the deck needs one more
  than the place it should land. This is why the profile records the model
  and divider slides' positions.

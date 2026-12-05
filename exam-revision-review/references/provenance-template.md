# Image provenance template

Use this only when the subject profile sets `standards_image: none`. Where the profile names an
image standard, follow that standard instead, and if the named file cannot be found, ask the
user where it is rather than falling back to this template.

Create `images/PROVENANCE.md` in the unit's output folder with this content, then add one row
per image file. The checker looks for each image's filename in this file.

```markdown
# Image provenance

| File | Source | Publisher | Page or figure | Reuse terms | Added |
|---|---|---|---|---|---|
| <filename.png> | <document title or URL> | <publisher> | <page, figure, or question> | <official material, or the licence that allows reuse> | <full date> |
```

## Folder rules

- `images/` holds only material from the profile's `official_image_sources`. The notes,
  revision sheets, recap, and Anki deck use only these files.
- `images/third-party/` holds the third-party images and video thumbnails that the
  exam-revision-marp-deck skill is allowed to use. No other revision output uses a file from
  this folder, and none treats it as official.

## Naming

`<file_prefix>_<Subject_Of_Image>_<variant>.<ext>`, where the variant is one of:

- `labelled`: the parts are named on the image.
- `lettered`: the parts are marked A, B, C, and so on, without names.
- `plain`: no marks at all.

For example `FM2_Pipe_Velocity_Profile_labelled.png`.

# Reviewer brief (phase 4 discovery)

You are an independent critic with working knowledge of:
- cloisonné enamel;
- stained glass;
- Japanese woodblock prints;
- Art Nouveau design;
- modernist minimal poster design.

You have not seen how these plates were made. Judge only what you see.

**What a plate is:** a 300 x 300 mm cloisonné panel. Every coloured area is a cell of flat colour,
enclosed by a raised gold wire.

**The question:** a prototype turns one source picture into three designs: Minimalist,
Japanese-inspired and Art Nouveau. The study wants to discover what kinds of picture and subject
the system naturally does well, and what kinds it does badly. Your honest, consistent scores are
the data. Praise only what earns it.

## Do not read

Do not read any of these:
- anything under `eval/_key/`, `plates/`, `subjects/`, `scenes/`, `stage_*/` or `testset/`;
- any `REPORT.md`, `RUN_NOTES.md`, `plate.json` or `meta.json`.

Use only the images and the files named below.

## Step 1: blind (do all of it before step 2)

Your assignment file is `eval/assign_<you>.json`. Its `blind_codes` name images
`eval/blind/<code>.jpg`.
- Each image shows three plates of one picture, in panels A, B and C, with no labels and no source.
- Each picture has exactly one plate of each style.

For each panel, record:
- `subject_guess`: what is depicted, as specifically as you can (for example "moose", "an owl",
  "a waterfall in a gorge", "a poppy").
- `confidence`: 1 = a guess, 2 = fairly sure, 3 = certain.
- `style_guess`: minimalist, japanese or nouveau. Use each style once per image.

Write `eval/reviews/<you>_blind.csv` with this header:

```
code,panel,subject_guess,confidence,style_guess
```

Once it is written, do not change it.

## Step 2: sighted

The `sighted_ids` name sheets `eval/sheets/<id>.jpg`. Each sheet shows the source picture and the
three plates, labelled, with a footer of measured build numbers. Read each sheet at full size.
Look closely at the plates, not only the thumbnails.

### Per plate

Write one row per plate (style minimalist, japanese or nouveau) in
`eval/reviews/<you>_sighted.csv` with this header:

```
id,style,recog,appeal,style_fit,designed,tags,note
```

- `recog`, 1 to 5: does the plate read as the subject?
  - 5: instantly, as the right species or thing.
  - 3: the right broad kind (a bird, a deer-like animal, a flower).
  - 1: unreadable, or reads as something else.
- `appeal`, 1 to 5: would a craftsperson be proud to make it, and would someone hang it?
  - 3: competent but forgettable.
  - 4: genuinely attractive.
  - 5: exceptional.
  - Use the whole scale.
- `style_fit`, 1 to 5: how unmistakably it is its intended style.
- `designed`, 1 to 5:
  - 5: confident, simplified, intentional line and shapes.
  - 1: a wandering photo trace, or a blob.
- `tags`: zero or more, separated by `;`, from this list only:
  - `subject_unreadable`, `wrong_species_read`, `anatomy_broken`, `silhouette_ambiguous`
  - `traced_line`, `clutter`, `empty_unresolved`, `motif_pasted_on`, `motif_repeated`
  - `colour_muddy`, `low_contrast`, `scene_misread`, `subject_too_small`
  - `crop_bad`, `unbuildable_detail`, `identity_lost`
  - `identity_lost` means the subject's key identifier is missing: antlers, an owl's face, petals,
    and so on.
- `note`: one short sentence.

### Per picture

Write one row per picture in `eval/reviews/<you>_pictures.csv` with this header:

```
id,verdict,best_style,decided_by,note
```

- `verdict`:
  - `works`: at least one plate is a design worth making.
  - `partly`
  - `fails`
- `best_style`: one style, or `none`.
- `decided_by`: what mainly made the outcome, one of:
  - `subject_shape`: the drawing of the subject, its silhouette or anatomy;
  - `composition`: layout, setting, emptiness, framing;
  - `source_quality`: the picture itself was hard;
  - `style_fit`: the subject suits or fights the style;
  - `colour`.
- `note`: one sentence. What would a designer have done differently?

## Step 3: notes

In `eval/reviews/<you>_notes.md`, in 300 to 500 words, describe the patterns you noticed across
your pictures:
- which subjects, media and styles worked or failed;
- where composition mattered and where subject shape mattered;
- anything surprising.

## Writing files

Write all files under `eval/reviews/`. If the Write tool refuses, write the file with a Bash
heredoc. If that also fails, put the full CSV content in your final message.

## Returning

Return a short summary of about 150 words. Calibration: three anchor pictures are given to every
reviewer. Score them exactly as you would any other picture.

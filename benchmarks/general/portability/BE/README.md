# Photo catalog rendition planning

A catalog queues a square tile for the contact sheet, a screen preview for
inspection or a full-resolution export. Each row is a fresh decision about
one photograph and one output. A tile can move from background prefetch to
visible work while still pending. Processing a row only plans work. It never
changes the next snapshot or assumes a render has finished.

## Input

Each case contains a tuple of 128–768 rows and an empty request tuple. Each
row has 13 plain integer fields, indexed from zero. Nonnegative fields are
at most 2³⁰ − 1.

| Index | Meaning |
|---|---|
| 0 | Nonnegative catalog ID for associating a result with the source photo |
| 1 | Mode, 0 tile, 1 screen preview, 2 export |
| 2 | Attention, 0 background, 1 visible, 2 explicit request |
| 3 | Rating from 0 to 5 stars |
| 4 | Mark, −1 rejected, 0 unmarked, 1 picked |
| 5, 6 | Positive original width and height in stored pixel order |
| 7 | Orientation from 1 to 8, with axes exchanged for 5 through 8 |
| 8, 9 | Embedded preview width and height in stored order, both zero if absent, otherwise positive and within the original bounds |
| 10 | Nonnegative edit revision, zero for an unmodified image |
| 11 | Last rendered revision for this mode, −1 if missing, otherwise 0 through the current revision |
| 12 | Original available locally, 0 no or 1 yes |

## Decisions

`compute(row)` returns four integers in the order action, priority, display
width and display height. A current rendition or a rejected background job
returns four zeros. For other jobs priority increases with attention, then
picked status, then stars. The score is one plus 12 per attention level,
six for a pick and one per star. A visible or explicitly requested reject
ranks like an unmarked photo.

A tile crops a square with side equal to the shortest of 256 and the two
source dimensions. A preview fits within 1920 by 1080 after orientation,
preserving aspect ratio without enlarging. Round dimensions down with a
minimum of one pixel. An export uses the full oriented dimensions.

Action 1 uses a locally available embedded preview when the original is
unedited, the mode allows it and both preview dimensions cover the target.
Exports always require the original. When the original is needed, action 2
renders locally and action 3 requests retrieval. For example, a picked,
five-star image measuring 4000 by 3000 with orientation 6 needs an 810 by
1080 screen preview. An explicit request at revision zero with no previous
render and a 1440 by 1080 embedded preview yields `(1, 36, 810, 1080)`.

## Workloads and checks

`cases(seed)` uses a local seeded generator. Ordinary browsing covers eight
to nine pages of 24 photos, with eight prefetched tiles per page, selected
inspections and a final batch of picked exports. The adverse case combines
320–448 outstanding jobs after migration. Their dimensions, attention,
modes and local availability vary, with no finished renditions recorded.

`special(rows, requests)` maps the planner directly over the stream and
materializes every answer in order. Work and output space are linear in
row count with constant auxiliary space. This policy models metadata only.
It assumes edits preserve geometry and embedded previews share the source
orientation. It excludes decoding, transfer and actual queue execution.

Run `python3 -B check.py` with Python 3.10 or newer in this directory for
independent comparisons, field access checks and boundary examples.

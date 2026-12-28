# Product photo proof sheets

A catalog editor plans one proof sheet from a snapshot of photo metadata.
Every input row receives an answer in catalog order, so the editor can
associate actions with rows without copying identifiers into the results.
There are no separate requests. The planner does no image or file I/O.

## Input

Each row has ten nonnegative signed 31-bit integers in this order.

| Index | Field | Meaning |
|---|---|---|
| 0 | Photo number | Catalog identifier |
| 1 | Product number | Item shown in the photo |
| 2 | Selected | 1 for this sheet, 0 otherwise |
| 3, 4 | Width, height | Positive pixel dimensions after cropping and before rotation |
| 5 | Rotation | Clockwise quarter turns from 0 to 3 |
| 6 | Edit revision | Positive version covering every change affecting the proof |
| 7 | Proof revision | Zero for no proof, otherwise the stored version up to the edit revision |
| 8 | Original available | 1 for local access, 0 for offline |
| 9 | Stars | Editorial rating from 0 to 5 |

Both batches from `cases(seed)` use the same 512 synthetic frames for
32 products. The ordinary sheet includes one pick per product and leaves
480 frames idle. The adverse sheet includes every candidate for comparison.
A local seeded generator varies the picks, dimensions, orientation,
versions, availability and ratings. Selection is explicit, so changing
a rating alone does not change the plan.

## Decisions

`compute(row)` returns three integers giving action, width and height.
Unselected frames receive three zeros. Action 1 uses a current proof
even if the original is offline. Otherwise action 2 requests a new render
from a local original and action 3 reserves a placeholder for an offline
one. A matching revision assumes the proof exists locally and uses the
same fixed rendering profile.

The planner rotates first and fits inside 1600 by 1200 pixels without
enlargement. It rounds the secondary dimension to the nearest pixel,
rounding halves up and keeping at least one pixel. For example, an
unrotated 3200 by 5 crop with a stale proof and a local original gives
`(2, 1600, 3)`. Placeholders use the same geometry to keep the layout stable.

`special(rows, requests)` builds the answer tuple in one pass. It tests
selection directly and calls the planner only for selected frames. The
selected path repeats the flag check. Work and result storage are linear
in row count, including a temporary list of answers. No state survives
between batches. The plan cannot detect a missing proof whose revision
was recorded incorrectly.

Run `python3 -B check.py` in this directory with Python 3.10 or newer.
The checks use an independent rational scale calculation and cover order,
exact types, integer indexing, rotations, rounding and offline originals.

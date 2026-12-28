# Finding the first camera sample to reach a guide

Target F's `stock` operation can also navigate a camera track in a drawing editor. A camera pans across a wide illustration, pauses and backs up to frame each detail. The editor needs the earliest recorded sample at or to the right of a vertical guide. A reverse pan can put many later samples to the left again.

The camera starts at horizontal position zero. Each fixed row gives elapsed milliseconds and two nonnegative integer distances in pixels, right and left. The cumulative difference is the current horizontal coordinate. An integer event requests a guide position in pixels. An edit replaces the row at a zero-based index. A hit returns the index, timestamp and actual coordinate. A miss returns `None`. The editor checks samples in order without interpolating between them.

## Two editing patterns

`cases(seed)` builds eight pans with samples spaced 100 milliseconds apart. Each job makes the same twenty selections on the same original track. The editor checks a guide before and after each adjustment. It snaps the chosen sample to a 16-pixel grid, advancing to the next guide if already aligned or if moving left would cross the canvas edge.

* **Ordinary** edits move a single keyframe. One relative movement changes and the next absorbs the correction.
* **Adverse** edits translate a selection spanning three to six shots. Interior relative movements stay fixed. The two changed movements can now be hundreds of samples apart.

Both jobs issue forty requests and forty row replacements. A single receipt correction can change every later inventory balance. Here the paired edits preserve all positions beyond a selection. The first crossing can still move to a distant, unchanged sample.

## Specialist

`special` copies the rows and saves every coordinate and running maximum. The maxima form a sorted sequence, so binary search finds the first crossing in any valid prefix. Events arrive in order. The method tracks the length of the valid prefix and the last index where a saved state might no longer follow from its saved predecessor and current movement.

When the valid prefix has no hit, recompute from its end. At or beyond that last index, a matching coordinate **and** maximum allow reuse of the remaining suffix. The two values determine the next state given the next movement. A match on only one value is insufficient. If a hit interrupts repair, mark the following sample for checking because its saved state may depend on the old predecessor.

Setup and auxiliary space are linear in the track length. Each edit updates the row and two bounds. A query can require a full scan in addition to binary search. Long selections and changes to a peak can delay convergence. Short sessions with shallow hits may never justify the initial pass.

Run `python3 -B -bb check.py path/to/trial.py` with Python 3.10+ and the trusted target file. An independent reference translates absolute coordinates after each edit and scans for the first crossing. Checks include both seeds, ties, misses, timestamp changes, interrupted repair and edits that change the final position.

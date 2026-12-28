# Circular sticker cut previews

Target T accepts points and circular constraints under the operation name
`delivery`. Here each point is a possible center for a circular cut of
radius 120. The designer wants a live map of which cuts preserve every
motif and its required border.

## Geometry and workload

Each motif has a circular footprint including its border. A cut contains
the whole footprint exactly when the distance between centers plus the
footprint radius is at most 120. Each rule stores the motif center and
the squared radius `(120 - footprint_radius) ** 2` of the allowed region
for the cut center. All coordinates and radii are integers. The
footprints fit individually and tangency is allowed. The model assumes no
other cutting constraints.

The ordinary design has five motifs. The designer drags one at a time,
with intermediate previews during movement. Candidate centers form a
17 by 11 snap grid in row order. Nearby positions along the drag share
most of their geometry. This differs from scattered depots with independently
changing customer locations and radii.

The adverse design uses a finer grid near the intended center. A proofing
pass visits four corner motifs in sequence to adjust their borders. Each
change needs a separate preview. Many cuts can stay eligible, leaving few
failed constraints to reuse, and consecutive edits switch motifs.

## Specialist

`special` groups consecutive points by horizontal scanline, starting a new
run whenever the height changes or the horizontal coordinate decreases.
For each disk, subtract the squared vertical distance from its squared
radius. A negative remainder excludes the run. Otherwise the integer
square root gives the horizontal reach. Two binary searches find the
inclusive span of qualifying points, with duplicates retained.

A table stores masks for prefixes of a run, using one byte per candidate.
Exclusive OR of the two prefix masks selects the span. Shifts put its bytes
in the original positions. The specialist intersects the disk masks and
emits one byte string initially and after every edit. A one means the cut
fits. Only the edited disk needs a new mask. All setup occurs within the
call and no future edits are inspected.

For S runs of maximum length L, a disk needs at most S square roots and
2S binary searches. Each preview intersects the current masks and writes a
byte per point. Wide integer operations scale with mask length. The prefix
table occupies quadratic space in L. Scattered points can produce one run
per point, and repeated rules are recomputed. The specialist supports the
point and disk operation only.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later.
The check compares every preview with a direct distance calculation and
covers empty inputs, repeated points and rules, irregular order, exact
boundaries and large coordinates.

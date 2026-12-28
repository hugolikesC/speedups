# Label clearance on a transit diagram

This workload uses AF's `schedule` operation for a single horizontal row
of station names. The editor wants to know how many names can remain on a
diagram at each spacing setting. Markers stay visible even if the editor
omits their labels. All names have equal priority.

Each fixed text box is a half-open interval of logical pixels with a unit
score. Its width includes a total margin of one em. Two consecutive boxes
may be displayed together when the left edge of the next is at least the
requested gap beyond the current right edge. Exact equality is allowed.
The result is a tuple of maximum scores in query order, including repeats.

For example, boxes spanning [0, 12), [14, 26) and [28, 40) give answers
(2, 3, 2) at gaps (3, 2, 3). The boxes never move or wrap.

## Inputs

* **Ordinary** models a layout preview with 48 to 64 stops. It shows the
  current setting first and then every whole-pixel gap from zero to two
  em. The current value occurs again in the grid.
* **Adverse** compares two settings on a compact strip of 22 to 32 stops
  after resizing. The proposed gap adds one to three pixels. With only two
  queries, there is little room to amortize planning or sorting of queries.

Both use synthetic widths from three to twelve glyphs, a font size of
11 to 16 pixels per em and irregular distances between stop centers.
The inputs keep the physical order of the stops. Varying name widths
can change the order of the right edges. This distribution has spatially
anchored labels and a small grid of clearances, unlike independent job
intervals with different rewards and many turnaround requests.

## Specialist

`special` sorts by right edge, checks the scores and computes each distinct
gap once. For equal scores it takes the earliest finishing eligible box.
Replacing the first choice of any optimal set by this box leaves at least
as much space for every following box. Repeating the exchange proves the
count optimal. For unequal scores the code instead keeps increasing best
scores and uses binary search to find the last compatible improvement.

With n labels, u distinct gaps and q requests the equal-score path costs
O(n log n + un + q) expected work with a local dictionary. The weighted
fallback takes O(n log n) per gap. Extra storage is O(n + u) beyond the
answers. All setup belongs to the call. The result gives only scores.
Rotated text, multiple rows and adjustable anchors need a different model.

Run `python3 -B check.py /path/to/trial.py` with the AF source and Python
3.10 or later. The checks compare all four methods with a separate
longest-chain calculation and enumerate subsets for small cases.

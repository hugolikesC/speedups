# Paginating captioned photos in catalogue editions

A print editor previews regional editions of a 24-page catalogue. Each
of twelve sections has two pages. An introduction starts on the first
page of its section. A photo and its caption must stay together. They go
after the introduction if they fit, otherwise at the top of the second
page. Sections have reserved pages, so an overflow cannot move later
sections.

Each request is `256 * section + cells` with a zero-based section number
and a caption length of 0 to 255 fixed-width cells. A frame first applies
all layout changes, then returns one page number per request in order.
Repeated requests may belong to different editions.

## Layout rules

Each page has 648 usable points. The fields for a section give the
introduction height (0 to 648), photo height (72 to 336), column width
(144 to 432) and style (0 to 3). Style zero and the global switch
`captions = 0` suppress text. Otherwise the switch is one and styles
1, 2 and 3 select fine, body and large type respectively. Each face
has a cell pitch of 5 to 9 points, a line height of 10 to 18 points
and a gap above the caption of 0 to 12 points.

Wrap after the number of whole cells that fit in a line. Empty and
suppressed captions contribute neither lines nor gap. A panel occupies
at most 336 + 12 + 16 × 18 = 636 points, so it fits on a fresh page.
The raw score is the proposed bottom edge in continuous document
points. Rounding up to a whole page gives the final one-based page
number, including when the bottom edge lands exactly on a boundary.

For example, a 400-point introduction and 180-point photo leave 68
points. With a 12-point gap, four 14-point lines fit. At 30 cells per
line the first 120 cells fit, while cell 121 moves the entire panel.

## Proof traffic

The ordinary stream repeats the twelve-section master across sixteen
editions. A few captions differ locally. Four rounds of edits include
text corrections, photo and column changes, style adjustments and proofs
with captions off and back on. The adverse stream compares new layouts
and independently supplied captions across eight to twelve editions per
frame. Section order persists but the exact requests and field values
change frequently.

## Reusing a boundary

For each section the specialist keeps the number of caption lengths
that fit. If the image alone overflows, that number is zero. If captions
are hidden and the image fits, it is 256. Otherwise, subtract the gap from
the remaining room, count whole lines, clamp at zero, multiply by cells
per line and add one for the empty caption. Cap the count at 256.

All shorter lengths fit because wrapping cannot decrease the height
when text is added. A byte table holds the page numbers. Local edits
revisit their section and shared edits revisit all sections. Only the
lengths between the old and new boundaries need new entries. An unchanged
table and equal request tuple allow the previous immutable reply to be
shared. The table takes 3,072 bytes plus bookkeeping. Larger domains or
few requests per layout may make table construction expensive.

## Transfer to other calculations

A runtime can use the same idea given a known ordered input range and
a guarantee that the final output switches at most once from one fixed
value to another. Binary search finds the cut without a layout formula.
Keep the field reads of just the last fitting and first overflowing
inputs, or the one available endpoint for a uniform result. If those
reads stay unchanged, deterministic evaluation preserves both endpoint
answers. Monotonicity then fixes every answer between and beyond them.
On a dependency change, retest the endpoints and refresh their read sets.
Search again if the cut moved. Sampling alone cannot establish the
monotonicity guarantee.

Run `python3 -B check.py` to compare this boundary check, direct scoring,
line-by-line layout and the specialist. The hand example checks all
caption lengths across edits, including a font change while text is hidden.

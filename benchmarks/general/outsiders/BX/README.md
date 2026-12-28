# Live trim preview for an opacity mask

This application uses the BX three-value sum operation (`quota`) on
spatial samples. A graphics editor looks for the left edge of visible
ink on a scanline. It accepts a three-pixel window when its mean opacity
strictly exceeds 127 on a scale from 0 to 255. The exact integer test is
a sum greater than 381. A single opaque pixel in a clear area is too
narrow to set the edge.

Return the zero-based leftmost qualifying window start, or -1 for none.
Report the initial answer and another after each absolute pixel assignment,
including unchanged assignments. There is no padding, rounding of the
mean or lookahead. For example, the row (127, 127, 127, 128) starts at
index 1. Raising the first pixel to 128 moves the edge to index 0.

## Traffic

* The ordinary case models a 256-pixel stencil with several solid strokes
  and sloping edges. An artist paints or erases with a five-pixel brush
  at each edge and then revisits the edges in reverse order. Brush values
  are clipped to the opacity range. The editor receives individual writes.
* The adverse case uses an 80-pixel strip with a single faint shadow.
  Six opacity adjustments rewrite a nine-pixel profile from left to right.
  The shadow repeatedly disappears below the threshold, leaving the entire
  strip without a match. A search may have to inspect all remaining windows.

These edits follow the edges of spatial features. The ordinary passes
revisit a sequence of contours, while the adverse trace repeatedly alters
one small area. Both use the same rule. The local seeded generator varies
the shape and edits without consulting any implementation.

## Specialist

`special` supports the three-value sum operation. It copies the current
samples and stores just the first match. On an increase, an existing match
stays valid. Check only the affected earlier starts in ascending order.
On a decrease, earlier failures remain failures. If the winner disappears,
resume searching one position beyond it. A missing winner is represented
internally by the number of valid windows.

For n pixels, setup takes O(n) time and space. Most edits need at most
three local tests. Losing the winner can require another O(n) scan, so an
alternating edge can make this control expensive. The ordered output uses
one additional entry per write. The update rule relies on a fixed width
and a sum monotone in each pixel.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or newer. The
checks compare complete typed answers for both seeds, short rows, exact
ties, reversals and edits beyond the visible edge.

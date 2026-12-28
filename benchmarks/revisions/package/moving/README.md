# Framing a moving selection of a pen trace

A drawing editor previews a selected stretch of recorded pen motion. To
frame the preview it needs the rectangle enclosing the path, including
the starting point. The editor also reports how many samples are selected
and where the pen finishes relative to the start. Each save supplies the
complete selection as bytes. No selection coordinates or edits accompany it.

## Input and result

Each byte contains two signed four-bit displacements in two's complement.
The high four bits give horizontal motion and the low four give vertical
motion. Each ranges from −8 through 7. Positive motion goes right or up.
All byte values are valid, and every selection starts at the origin.

The result is a tuple containing the sample count, final coordinates,
lower left corner and upper right corner. For example, the bytes 3F E4
in hexadecimal move the pen by (3, −1) and then (−2, 4). The result is
`(2, (1, 3), (0, -1), (3, 3))`. Reversing the two moves preserves the
endpoint but changes both corners. Empty input has count zero and all
three points at the origin. A zero byte adds one stationary sample.

## Combining fragments

The second path begins at the endpoint of the first. Translate its two
corners by that endpoint, then take the minimum and maximum coordinates
of the two rectangles. Add the counts and displacements. This constructs
the exact bounds of the concatenated path for any cut. Grouping multiple
joins in either order gives the same result because translations add and
each point retains its position in the complete path.

The scan visits each sample once with constant auxiliary space. A merge
takes a fixed number of integer operations. The independent reference
materializes the horizontal and vertical coordinates and finds their
extrema separately. The summary covers the path of the pen tip. Brush
width and any drawing outside the selection are excluded.

## Traffic and checks

The recording consists of short strokes with small variations in movement.
The first selection spans 24,000 samples. Each of six review passes pans
forward six times, moves back once and repeats the last save unchanged.
The two ends move by slightly different amounts. On alternate passes the
editor also straightens a short section near the middle, preserving its
endpoints. Earlier saves remain immutable.

Run `python3 -B check.py path/to/validate.py` with the revision validator.
It checks both seeds, motion and overlap, complete replies against the
reference, all single-byte moves and both orders of three-fragment joins.

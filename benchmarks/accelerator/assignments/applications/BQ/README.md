# Marking alternating block positions

A masonry drawing alternates blocks showing their long and short faces.
The offset measures the current block’s left edge in millimetres from a
survey mark. Negative offsets lie to its left. The other fields give the
current face width, the next face width and a uniform mortar joint, also
in millimetres.

One step advances by the exposed width plus one joint and exchanges the
two widths. With a 100 mm short face and a 10 mm joint, the long face
measures 210 mm. Either starting order advances 330 mm per pair.

After k steps the two initial widths contribute once each per pair,
with one extra copy of the first width for odd k. The joint contributes
k times. All transformation coefficients through 10¹⁵ steps fit in 50
bits. Starting within 25,000 mm of the mark and advancing at most 310 mm
per step keeps the offset below 2⁵⁹ mm in magnitude.

The model extends a straight course indefinitely. It excludes corners,
cut blocks and variation in joint thickness.

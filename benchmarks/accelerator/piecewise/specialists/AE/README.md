# Counting texture reads by intersecting pixel intervals

Each disk test has leading coefficient one and an even linear coefficient.
Completing the square gives an integer center and a squared horizontal
distance limit. For the spotlight, subtract one from that limit before
taking its integer square root. This excludes a pixel exactly on the rim.
Both focus circles include their rims. Clip the three intervals to the row.

Start every pixel at the lowest sample count. Add the middle increment
inside the outer circle and the remaining increment inside the inner
circle. Repeat this calculation on intersections with the spotlight to
count samples that incur shadow reads. Multiplying the two totals by their
respective costs gives the answer.

The calculation uses three integer square roots and constant storage.
It assumes nested focus circles. Every generated radius exceeds its vertical
offset, so even the adjusted spotlight limit is nonnegative. Independent
checks locate changes by binary search and compare costs at interval endpoints.

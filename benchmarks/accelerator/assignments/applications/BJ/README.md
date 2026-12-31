# Clearances between moving guides and a carton blank

A packaging layout simulator tracks two guide rails around a centred rectangular blank. Positions and half the blank width are in micrometres. Both rails shift sideways together each tick. The spread is the outward travel of each rail during that tick. A negative spread closes the gap. The ramp changes the spread for the next tick.

After each movement the simulator adds the signed clearance at each edge to its running total. Dividing those totals by the sample count would give mean clearances. A negative reading represents overlap in the layout. The model omits contact and travel limits.

The spread changes linearly, rail positions are quadratic and the totals are cubic. After t ticks the ramp coefficient in either total is (t + 1)t(t − 1)/6. Each transformation coefficient needs at most 150 bits through 10¹⁵ ticks. Such long passes test arithmetic beyond physical travel.

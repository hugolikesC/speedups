# A cut list from the number of treads

The layout advances one tread depth horizontally and one rise vertically per tick. Multiplying each increment by the tick count gives the total run and climb. Trim follows both outlines, so its added length is twice their sum.

The order of updates matters for the posts. Each pair uses the new height. For t ticks the starting height contributes twice its value t times. The first rise contributes to all t pairs, the next to t minus one pairs, and the last to one pair. Doubling this triangular sum contributes the rise times t times (t + 1). For instance, starting at 10 millimetres with two rises of 20 requires posts totalling 160 millimetres.

The calculation adds both lengths to the supplied stock totals and preserves the tread depth and rise. It handles signed inputs algebraically, even outside physical layouts. The number of integer operations is fixed. Through 10¹⁵ ticks, all six output magnitudes fit in 120 bits under the stated input bounds.

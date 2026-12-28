# When interval reuse pays

The approach transfers to online queries over fixed data when a solve
also reveals a range of parameters that preserve the complete ordered
answer. Across seeds 1 and 2, each batch of 144 widths produced only 2
and 4 distinct layouts respectively. In contrast, the two sets of 224
historical queries produced 144 and 141 distinct counts. For scattered
timestamps the competitor maps a built-in binary search directly over
the stream, avoiding proof and cache costs.

**Four misses can hide the next stable region.** Take ten tokens of
width 100. Query widths 100, 200, 300, 400, then every integer from 500
through 527. All 28 final answers are `(5, 10)`. The submitted policy
pauses learning exactly when this region starts. Its control flow
requires four certified layouts and 28 plain layouts. Always learning
takes five layouts on this input. This is a count of solves, with no
assumption about their relative cost.

The competitor fuses line bounds with break discovery and skips sensor
distance calculations inside the largest previously skipped radius.
Route search records the actual discovery edges, preserving parallel-edge
priority. Tightening keeps the chosen path until one of those edges is
lost. Relaxing cannot change discovery before the cheapest rejected edge
to an undiscovered vertex becomes eligible.

A hot interval and a sorted directory of up to 16 learned intervals
handle reversals. The directory resets on overflow. With rapid churn,
learning on every miss can waste work. Use `python3 -B check.py /path/to/trial.py`
to compare complete answers and exact types, including the pause example.

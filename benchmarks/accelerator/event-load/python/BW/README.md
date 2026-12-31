# Measuring time at each signed load

Up to two events need only interval lengths and their intersection. For larger batches each start adds its load and each end subtracts it. A difference array handles horizons up to three times the event count. Longer timelines use sorted endpoints.

Before applying a change, the sweep credits the elapsed time to the previous load. Simultaneous changes therefore contribute no intermediate durations. Any remaining time after the last change belongs to load zero.

A dictionary combines durations until it reaches 512 levels. Lookups take expected constant time, and the fixed cap bounds collision costs. Flushing the table may create repeated levels. A second array combines them when the load span fits twice the number of partial totals. Otherwise sorting brings equal loads together.

Both dense paths together take linear time. The general bound for n events is O(n log(n+1)) time and O(n+1) space. The cutoffs are heuristics.

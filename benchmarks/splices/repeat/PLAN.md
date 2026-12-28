# Repeat four methods in fresh processes

The [first comparison](../RESULTS.md) showed large differences in absolute times on the same machine. Keep H fixed, preserve the same complete inputs, and compare Whole, Blocks, H and Control in isolation from the other designs. Include every synthetic test stream and both public file histories. Keep setup, all replies and release within the same clock boundaries. Verify each answer outside the clock. No methods can be dropped based on a timing result.

Use six fresh worker processes per interpreter with CPython 3.13 and 3.15 and PYTHONHASHSEED=280173. Run one warmup, then four balanced passes per worker and stream. Vary stream order by a reproducible permutation and reverse every paired worker's order. Change the method row order each time. Keep the same number of measured appearances per position for each method. The same process contains all alternatives in one paired comparison.

Compute the geometric mean of paired per-stream ratios in each worker, then report the median, minimum and maximum across the six workers. Give the same summaries for ratios of summed median times. Report strict wins on each stream, worst and best worker ratios and every loss. Treat the two actual files as a distinct group throughout. These repeats examine sensitivity to ordering and scheduling on the same computer, not generalization to new applications.

# Opening an archive wing

The solver accepts the four fixed archive job formats and ignores source text.
It totals rack access, folder and box costs separately for each of six possible
series codes. Distributing each pull over these totals counts duplicate racks
and pulls in linear time.

There are n(n+1)/2 drawer spans. For each span the counts before, inside
excluding one drawer, and after sum to n−1. Symmetry gives each count the
same total across all spans. The solver multiplies before dividing to keep
the result exact, including for zero drawers.

Circulation conserves available plus borrowed boxes. Accumulated usage plus
remaining box-hours grows by the loan delay per issued box. Summing complete
schedule periods and a prefix gives total issues. Only the last one to three
hourly batches and any surviving initial loans determine the final queue.

Each label query follows paid hops directly. A free hop always stays put,
so the remaining hops cost nothing. This avoids building an index for at
most sixteen queries, though repeated walks still retrace paid hops.

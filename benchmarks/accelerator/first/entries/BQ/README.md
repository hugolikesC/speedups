# Schedule the next relevant edit for each position

A single frame takes the direct path. For longer jobs, the loop groups consecutive
frames with equal item tuples, including their order and duplicates. Plain jobs
can share the entire answer across such a run. Short watched runs recompute on
frames with assignments.

## When to run a score again

For a watched run of at least four frames and eight positions, the planner reads
the supplied edits ahead of time. It lists the dates on which each field actually
changes, ignoring assignments of the current value. The real field dictionary
still advances in frame order. A run with no effective changes needs one reply.

The first necessary evaluation at each position doubles as discovery. The reader
checks the next edit date of each field read and keeps only the earliest date.
The position goes into one batch for that date, or none if the inputs it read
will stay fixed. This avoids constructing lists of subscribers for every field.

Until that date the callback will see the same first read, take the same branch,
and see the same next read at every step. Purity then guarantees the same score
and final value. At the scheduled frame all replacements take effect before
evaluation. A fresh deadline is recorded even when a branch switch leaves the
answer unchanged. Two consecutive batches covering at least two thirds of the
positions send the second batch and the rest of the run to direct evaluation.

## Keeping a stable ranking

Sorting positions by decreasing value preserves earlier positions on ties. For
a small requested count k greater than one, the first sort retains up to 2k
positions as a reserve. The last retained value and position define a cutoff.
Later positions need one more unit to meet it because values are integers.

After an edit, the previous list plus entrants and minus departures contains
exactly the positions meeting that old cutoff. If at least k remain, every
excluded position ranks below them. Sorting this pool by position first and
then stably by value restores the tie order. The implementation rebuilds from
all values if too few remain or the pool exceeds half the board. For a single
winner or k above a quarter of the board, a relevant change triggers a fresh
selection without a reserve. Unaffected rankings can reuse the prior tuple.

## Work and limits

The sparse check uses 256 positions across 16 columns and 48 frames. Each edit
after the first frame changes one column. The schedule therefore calls for
256 plus 47 times 16 evaluations, or 1,008 per job, against 12,288 for full
recomputation. These counts exclude comparisons, storage, sorting and copying.

Comparing successive item tuples can inspect every position. Planning visits
every assignment in the run. Working storage covers field values, effective
edit dates, frame batches and a linear number of position records, plus the
requested output. A changed full reply copies all values. A full sort costs
O(n log n) for n positions. Frequent reordering discards the schedule, and a
widely read changing field can invalidate the entire board. Cheap callbacks,
short runs and repeated assignments can make the planner overhead dominate.
The thresholds are heuristics. The schedule requires the supplied frame batch
to be available in advance.

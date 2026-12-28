# Auditing interval summaries with a print collator

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` with
reviewed local modules. The script checks both implementations against
a separate calculation. A mismatch raises an error.

Each print job has a base duration and a transition table for the
collator. Its duration includes its absolute queue position and twice
the incoming collator state. A repeat keeps the position fixed.
The result includes the outgoing state, job count, elapsed duration
and sum of job completion times. Swapping jobs can change that sum.

The reducer delays every job in the second group by the duration of
the first. The oracle instead charges each job's duration once for
itself and once for each job that follows it. For large repetitions,
all test profiles return to the same state after ten more steps once
the first thirteen are complete. The oracle verifies that fact and
sums the remaining weights as ten arithmetic progressions. This is
specific to the test profiles.

| Case | Queries | Repeats | Replacements | Clears |
|---|---:|---:|---:|---:|
| Mixed print queue | 59 | 21 | 13 | 3 |
| Rotated laps | 4 | 226 | 2 | 1 |
| Clipped edits | 73 | 12 | 7 | 1 |
| Evictions | 259 | 259 | 1 | 0 |

The rotated case discovers a five-state loop, then enters it at a
different point through a path that merges with a saved route. Counts
straddle the distance to the anchor and reach 2⁶³ − 1. This tests
whether shared lap totals preserve the order of the initial and final
partial laps. The clipped tree has only one item in its right half.
Repeated edits must invalidate every ancestor along that path.
The eviction case revisits a position after 257 distinct positions
and uses the same opaque item at every offset.

Items and contributions reject comparison, hashing and truth tests.
Both implementations matched the oracle on all 941 operations each.
The audit checked exact types and values of 1,826 replies immediately
and after both engines were released. Each mutator returned None.
These cases exercise selected state graphs and cache boundaries.
They do not establish correctness for every reducer. A repeated sweep
over more positions than the plan capacity can evict a plan before
its next use, even when all the input objects are identical.

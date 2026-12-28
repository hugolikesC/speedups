# Switching between direct mapping and two kinds of reuse

A stream can replace nearly every key for several frames, settle into
small edits, then repeat exactly. Recording dependencies on every rewritten
key can cost substantial work before any key is seen twice. The processor
keeps an ordered prefix of keys and final values even after a direct map.
That lets the first sparse edit reuse results immediately. It builds a
dictionary from a valid prefix only when later requests suggest key reuse.

## Choosing a path

A valid complete frame with identical keys returns its saved reply.
Otherwise a sample of at most 32 positions combines a contiguous run
with spaced positions. When at least seven eighths align on a complete
frame of at least 64 positions, the processor compares every 32-position
block. It inspects unequal blocks for changed positions and abandons the
attempt after more than `max(4, n // 32)` differences.

For the remaining frames, the decision uses sample duplicates and distinct
sample keys already cached. With no dictionary, overlap with the previous
sample helps predict demand. Duplicates count three times on frames of
at least 96 items. The usual threshold is half the sample size. It falls
to a quarter if at least half the preceding positions avoided a score call.
Table growth before eviction gives the actual miss count. A fully invalidated
trace with poor reuse suppresses predictions based only on stale keys for
three frames. These are heuristics. A sample never authorizes a saved answer.

The direct path maps the score without tracing. It can still memoize the
second transformation when raw scores repeat, using a separate sample
and recent post hit counts. The indexed path stores final values by source
key and consults the post table only on source misses.

## Correctness

All replacement values are committed before evaluation. A watched miss
records the fields actually read. Keys sharing a read set are invalidated
together when a member field changes. With all recorded values unchanged,
a deterministic calculation follows the same branches and reads the same
fields. A recomputation records fresh dependencies. Direct results have
no trace, so any real field change invalidates them, including after
promotion to an index.

For sparse edits, unchanged positions retain valid final values. Ranking
orders positions by decreasing final value and then increasing position.
If each changed value was and remains strictly behind the old last winner
under that order, every winner and its position in the ranking survives.
Otherwise the processor ranks again. Equal final vectors can always share
the same reply. Duplicates remain separate positions.

## Work and limits

The plain phase example in `check.py` has four nearly complete rewrites
of 160 positions, four one-position edits and three exact repeats. At
capacity 160 the direct frames require 640 scores, the patches four and
the repeats zero. Evaluating every position would require 1,760 scores.
Block comparisons, output copying, postprocessing and ranking still cost
work. A poor sample can cause a failed block scan followed by a full map.

With capacity C and F fields, retained storage covers at most C distinct
source keys, C post inputs, ordered data of length at most C, the fields
and the distinct read sets. Those sets can consume O(CF) space. A field
edit may inspect every set and evict every key. Overflow retains the
ordered prefix and its source entries. Zero capacity keeps only field
state between requests. Temporary maps and vectors can cover a whole
frame. Ranking uses a maximum for one winner, a heap for small selections
and a stable sort otherwise. Larger integers increase comparison and
hashing costs.

A reusable runtime can separate the decision to retain a positional
result from the decision to index or trace it. This preserves a cheap
transition from rewriting to sparse reuse. Frequent changes to watched
fields, shifting positions or a capacity smaller than the frame reduce
that benefit.

Run `python3 -B check.py` for direct and ranked checks with and without
watched fields, including changes of branch, saved replies and cache limits.

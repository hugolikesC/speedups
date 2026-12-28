# Keep a live top k after score changes

Use `TopK` for a fixed set of items whose scores change in batches. For
example, a dashboard can show the two most urgent tickets after each
group of priority changes. Each position in the initial score tuple is a
stable ID. Higher scores come first. Smaller IDs win ties.

~~~python
from speedups.ranking import TopK

tickets = TopK((4, 9, 9, 2), k=2)
before = tickets.apply(())
assert before == (1, 2)

# Reassign two priorities together. Ticket 0 wins its tie with ticket 2.
assert tickets.apply(((0, 9), (1, -2))) == (0, 2)
assert tickets.apply(()) == (0, 2)
assert before == (1, 2)
~~~

## Contract

- Supply a nonempty plain tuple of plain integer scores and a plain
  integer k between 1 and the number of scores, inclusive. Scores can
  be negative or arbitrarily large. Bools and subclasses are invalid.
- Each call takes a plain tuple of plain pairs `(id, new_score)`.
  IDs are plain integers from zero through the last position. A batch
  may mention each ID once. Each value replaces the score absolutely.
  Repeating the entire batch is legal. The empty tuple reads the current
  ranking. The first call can already contain replacements.
- The result is a plain immutable tuple of exactly k IDs. Every earlier
  result remains valid. Start a fresh instance to change k or the ID set.
  Use one caller at a time.
- Wrong types raise `TypeError`. An invalid k, pair length, ID or duplicate
  ID raises `ValueError`. The whole batch is checked before any write.
  Rejected inputs leave the ranking unchanged. An exception during an
  edit rolls back the touched scores and discards the derived index.

For a simple independent check, update a list of scores and sort the IDs.

~~~python
def reference(scores, k, batch):
    for i, value in batch:
        scores[i] = value
    return tuple(sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:k])
~~~

## What work is reused?

The first call ranks the scores after its edits. Most rankings also keep a
sorted reserve below the visible winners. The last selected reserve ID
and its score fix an inclusive boundary. Every ID at least that good is
present. When a rebuild selects every ID, the boundary admits every score.
Later arrivals can also fill a reserve while leaving an older cutoff in place.

Updates compare both the old and new score against the **same** boundary,
including when its original owner moves. This gives the exact number of
qualifying IDs after the batch. If it reaches k, every winner belongs to
the old reserve or to the new arrivals. Sorting that union places the
qualifiers before all demotions. The implementation drops demotions,
shrinks an overgrown reserve and updates the visible prefix. If fewer
than k qualify, a new selection considers the whole score table.

For n IDs the auxiliary key for ID i is `i - n * score`. A one-point
score difference outweighs any ID difference. The keys are unique and
use Python's exact integer arithmetic. They are built only after an edit
reaches the reserve. A few changes can then use binary search and list
shifts. Bulk changes use sorting. Batches naming at least a quarter of
the IDs skip index maintenance and refresh directly if anything changed.

## Costs and limits

Construction checks and copies n scores. The first result and occasional
refills can require a full sort. For small k a regularly spaced subset can
supply a conservative score threshold. At least the requested reserve
size qualifies even within that subset. A skewed sample or many equal
scores can admit all n IDs. Initial or large-batch selection with k = 1
uses two linear scans. A later loss of the sole winner can trigger a
refill with a larger reserve.

Assume bounded-cost integers and ordinary dictionary operations. After
initialization, a batch of b replacements that stay below the boundary
takes O(b + 1) when `4*b < n`. A larger batch can trigger a full selection
even if all its changes are below the cutoff. An empty read after
initialization is constant time. The reserve target is
`m = min(n, max(32, 2*k))`. After maintenance it contains at most 2m
IDs. When maintenance keeps enough entries and `4*b < n`, up to eight
affected candidates with an existing index cost O(b + m + k), including
list shifts. A larger edit or a first index build
can sort O(m + b) candidates. A single demotion can deplete the reserve,
so the worst case for one call is O(n log(n + 1)). Space is O(n)
excluding earlier answers kept by the caller. Larger integers also cost
more per comparison, multiplication and stored key.

The [earlier ranking experiment](../benchmarks/sets/RESULTS.md) measured
a different, prevalidated implementation. Its sparse-update results
motivated this version. Full-table replacements and short streams favor
simple alternatives in some workloads. Compare the [checked package
protocol](../benchmarks/sets/package/PLAN.md) or measure your own data
including construction and the first reply.

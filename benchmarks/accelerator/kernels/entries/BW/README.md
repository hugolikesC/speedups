# Reuse after scoring and rank the exceptions

Create an instance with `make(score, post, initial, k, capacity)`. Each
`apply(items, changes)` processes all replacements before returning final
values or the first k positions. Both callbacks must be pure and total.
Only the watched score can depend on fields.

## Two kinds of reuse

The source cache stores final answers. A watched evaluation records the
distinct names it read. A changed field invalidates every reader, and
invalidation removes all its old subscriptions. If no observed field
changed, the same inputs lead to the same sequence of reads, including
branches. Recomputed keys acquire fresh subscriptions even when their
final values stay equal.

Different keys can have the same raw score. For example, two independent
totals can both reach 17. Only the total determines the second calculation,
so an answer for 17 remains valid across field changes.

For 32 or more fresh scores, sample up to 16 evenly spaced entries. Count
repetitions and distinct sample hits in the post cache. With fewer than two
such reuse opportunities, apply the post function directly and retain at
most the sample from that batch. This avoids building a second full index
for nearly unique scores. Otherwise evaluate each distinct uncached score
once and gather answers in order. A constant sample needs an exact count
before a single result can be broadcast. Even a misleading sample only
changes the work.

Each cache holds at most the requested capacity between frames. On source
overflow keep the first distinct keys that fit and rebuild their subscriptions.
On post overflow replace the old entries, favoring a frequent sampled score
when a shared batch is too large. Capacity zero keeps only field data
between frames. An ordered frame is retained only when it fits.

## Large tie groups

When a proposed common value covers at least seven eighths of positions,
store the exceptions by position. Start with positions in increasing order,
then stably sort the higher exceptions by descending value. Fill remaining
places from the gaps between exception positions. Only if those run out
are lower exceptions needed. For scores `(5, 9, 5, 1, 9, 5)` this ordering
gives `(1, 4, 0, 2, 5, 3)`.

On a repeated retained frame, build an occurrence index on the first small
ranking update. Patch every occurrence of each changed key. If exceptions
grow too numerous, reconsider the common value or use a full stable sort.
Changing order also rebuilds the ranking. Earlier tuples remain immutable.

## Costs and limits

For n positions, initial grouping and projection take expected linear work
plus callbacks and field tracking. Cache replacement can also copy retained
dependency edges. Sparse ranking costs O(n + r log r + k) for r exceptions,
including the count and position scan. A patch can avoid the scan, though
checking input equality can still visit n positions. General sorting costs
O(n log n). With F fields and capacity C, persistent storage is O(F + C + D)
entries for at most D = C times F read dependencies. Frame-local data can
use O(n) further entries. Integer operation costs depend on bit lengths.

A runtime can adopt the post admission rule independently of ranking.
Periodic data can fool the sample, and rapid churn can displace useful
entries. For cheap callbacks, managing dependencies and indexing duplicate
positions can cost more than direct replay.

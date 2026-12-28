# Suppress duplicate work on the first batch

A direct loop evaluates both callbacks once per position. If a page repeats
eight item codes in order 32 times, a table can serve all 256 positions
after eight evaluations of each callback. A page of distinct items could
pay for 256 insertions without a single hit. The choice here uses the item
codes already present in the request. There is no trial execution.

## Choosing when to keep answers

The first page can go straight through the callbacks. Plain evaluation uses
two nested maps. Watched evaluation passes a field lookup to each score
call. For pages of 16 through 4096 items the planner first inspects at most
64 positions, using two short runs on longer pages. It looks for repeated
codes and for overlap with the previous page.

For a sample of s positions in a page of n, a new table needs at least two
repeats and at least s squared divided by 2n repeats. This scales the test
with the number of pairs in the sample. Two samples from consecutive pages
can also justify indexing the previous results. If they contain a and b
distinct codes and the previous page has m positions, the test requires at
least two common codes and at least half of a times b divided by m. The
latter estimates half the expected overlap for uniform samples of a shared
set of m codes. The windows are deterministic. These rules are heuristics.

On admission a dictionary computes missing entries as positions arrive.
There is no need to enumerate all distinct keys in advance. Seeding from
a previous page uses its actual values, including when only the winning
positions were returned. That pass is allowed only if the old page is at
most twice as long as the new one.

An existing table must cover at least half the sampled distinct keys.
The planner drops it if one new key per position could grow it past
8192 entries. If more than three quarters of a page of at least 128 items
actually miss, the next large page uses the other pair of windows. This
helps when a repeated heading hides mostly fresh data.

## Exact answers

Every actual field change discards both the table and previous page reuse
before scoring. Even a field that no item reads has this effect. With
unchanged fields, equal items have equal final values under the purity
contract. An identical consecutive page can reuse its whole reply. A
partial hit saves only the computation for that key. Each occurrence still
gets its own position.

For one winner, the first maximum wins. For a small requested rank k on
a long page, a strided sample of final values supplies a lower bound on
the kth largest value. At least k sampled positions already reach that
bound. Only positions strictly below it can be discarded by this test.
The remaining indices enter a stable descending sort in input order,
preserving all ties. Other ranked queries use the full stable sort.

## Costs and limits

With ordinary dictionary hashing, evaluation takes expected linear work
in the input plus callback costs. The table bound counts entries.
Integer width affects storage, hashing and comparisons. Colliding
keys can make probes expensive. The planner also holds the fields and
position values for up to two adjacent pages in addition to the replies.
Ranking can use linear temporary space and O(n log n) work.

A repeated prefix can still fool both pairs of windows. Reuse elsewhere
can go unnoticed, and cheap callbacks can cost less than a dictionary
miss. A low ranking threshold can leave nearly every position to sort.
The bounded checks in check.py compare full replies and exact types with
fresh evaluation and an independent sort, including conditional reads,
signed large integers, ties, cache turnover and seeded random histories.

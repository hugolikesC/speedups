# Filtering changes before a shared calculation

**Verdict — a niche optimization.** A 32-entry lookup table eliminates
general memoization on this task. A reusable input filter still reduces
work on both implementations. For three simulated station displays it cut
the optimized table's slot calculations from 29,842 to 2,738. All 71,874
output fields still had to be returned. Three adverse families erased the
saving. These are work counts with no elapsed-time claim.

## Transfer and competing solution

Each of 96 departures has a forecast `x` in synthetic seconds. At observation
`a` the board uses `q = clamp((x - a) // 30, 0, 31)` complete half-minutes.
For 12 groups with fixed walking requirements and passenger counts it reports
the number who can make the departure and their mean spare half-minutes
rounded down, or −1 for an empty group of eligible passengers.

The table competitor puts passenger counts into 32 bins by walking requirement.
Advancing one bin adds the previous eligible count to the total spare time.
Newly eligible passengers contribute zero spare time. This gives the entire
answer table in 12 histogram additions and 32 recurrence steps per instance.
An unchanged observation requires only the edited departures. When it moves,
the ordinary table checks every row. It keeps 32 result pairs, one forecast
and one result reference per row, and needs a temporary 32-bin histogram.

## Improvement

`Crossings` takes a sequence of integer positions and a fixed positive width
`w`. Its updates accept an integer anchor and a dictionary of row replacements.
Only the floor quotient may be observed downstream. For example, changing
the anchor from 0 to 1 with `x = 29` and `w = 30` leaves the quotient at zero
while the raw difference changes. Publishing raw differences would be wrong.

For a fixed row, `floor((x - a) / w)` changes on the step from `s - 1` to
`s` precisely when `s ≡ x + 1 (mod w)`. Index rows by that residue. Visit
residues in the open-left, closed-right interval between the two anchors,
even on a backward jump. Below one period these buckets are disjoint. Skip
explicit edits during this visit, then emit each edited row once from its
new position. All omitted quotients remain valid. The order of update pairs
is internal. Final results follow the requested projection with duplicates.

This needs a declared translated quotient. It cannot be inferred safely from
arbitrary callbacks. The same filter works for page numbers under a shared
scroll offset or service intervals under a shared usage counter. A downstream
clamp can suppress more changes. The filter conservatively emits them.

A sparse step visits `d` bucket headers for a movement of `d` units. With
`k` candidate IDs and `e` explicit edits, expected work is `O(d + k + e)`
under ordinary dictionary costs. A scan caps large steps or dense coverage.
A lazy build costs one insertion per row. The index holds one membership per
row in at most `min(n,w)` nonempty buckets. It can return up to `n` temporary
pairs. Half a roster of explicit edits discards the index, which avoids
maintaining it during wholesale revisions. Rebuilding after such changes
can be costly. Python container capacity and object bytes are unmeasured.

## Attempt to falsify the original mechanism

The graph runs use the same published-value and private-snapshot algorithm.
The split form caches at raw seconds, with quantization inside the body.
The fused form makes `q` the region root. The indexed form places Crossings
before the same bucket calculation and leaves the graph engine unchanged.
The graph body computes eligible count, total spare time and mean. Each
cache record costs six logical fields including the two recency links.
The budget holds 32 such records.

The concourse stream has 549 forecast edits over 34,560 possible row edits,
small anchor movements, pauses, reversals and a jump of one full period.
Totals include initialization for all three seeds.

| Work | Split | Fused | Indexed |
|---|---:|---:|---:|
| Setup nodes / operand references | 1,440 / 2,016 | 1,152 / 1,728 | 1,152 / 1,440 |
| Supplied input pairs | 1,200 | 1,200 | 2,738 |
| Heap push and pop pairs | 29,842 | 29,842 | 2,738 |
| Slot calculations | 29,760 | 29,842 | 2,738 |
| Walking-group tests | 62,784 | 2,304 | 2,304 |
| Total callbacks | 67,392 | 30,130 | 3,026 |
| LRU hits / probes | 82 / 2,400 | 2,527 / 2,623 | 2,527 / 2,623 |
| Inserts / evictions | 2,318 / 2,222 | 96 / 0 | 96 / 0 |

Discovery reads the graph, identifies 96 single-entry regions per instance
and interns one body shape. The split form bypassed 27,442 body probes after
cold streaks. Moving the key past quantization helps greatly. The table
fills all 96 slot entries across the three runs by recurrence without any LRU or
graph traversal. Callback counts across different graph decompositions do
not by themselves measure equal work.

The index additionally built 288 memberships, inspected 507 buckets, tested
1,644 row IDs against edit dictionaries and checked 549 edited phases.
There were 543 moves, each a removal and insertion. Break-even for the table
requires the savings from 27,104 skipped divisions, clamps and lookups to
exceed all index and pair-building work. Ordered output assembly is common.

| Adverse input | Table row visits | With filter | Extra work |
|---|---:|---:|---|
| All phases cross together | 34,848 | 34,848 | 288 memberships built and 360 bucket probes |
| All forecasts replaced every frame | 34,848 | 34,848 | Scan fallback, temporary pairs, no index build |
| Alternating synchronized moves and half-roster edits | 26,208 | 26,208 | 17,280 memberships built and discarded |

## Reproduce

Run `python3 -B independent.py` for the standalone comparison. To replay
the graph columns, add the directory containing the original `experiment.py`
as a positional argument. Both paths use Python 3.10+ and its standard library.
Synthetic seeds 6173, 9421 and 17137 each produce 121 replies of 198 integer
fields per family. All replies are retained and compared with an independent
literal group walk after subsequent updates. The script also verifies 3,987
signed quotient transitions for widths 1 through 9. Counters are summed
across seeds except `peak`, the largest single cache occupancy.

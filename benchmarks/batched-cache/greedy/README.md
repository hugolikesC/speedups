# How close is longest-first batching to the best cuts?

Take the longest prefix of whole rows that fits, then repeat. For unit-cost
evaluations, greedy uses **at most twice the optimal calls minus the increase
in cache occupancy**. On the 4,112-request cycle in [Q](../Q/README.md), this
simple rule needs 81 calls and the best grouping needs 80. Serving the rows
individually needs 4,112. The 51.4-fold comparison is against singleton
delivery. It measures the value of being allowed to change delivery boundaries.

## Model and proof

Use finite lists of string IDs, a fixed pure evaluator, and a positive group
limit `L` measured in requests. Each original row fits. A group joins adjacent
whole rows. Scratch can hold the entire entering cache plus all new answers
until the group ends. Retain the last `K` distinct IDs by recency, for `K ≥ 1`.
Both policies start with the same possibly warm cache. Call counts exclude
planning, copying and delivery. No priority claim is made.

The boundary cache is fixed by the preceding requests alone. For a group
with incoming set `C` and requested set `U`, the minimum call count is
`g = |U − C|`. Keep every answer until the boundary and evaluate each missing
ID on first use. The occupancy gain is `f = min(K, |C| + g) − |C|`.

**One split adds at most `g − f` calls.** If the first part has ID set `A`,
its boundary discards `max(0, |C ∪ A| − K)` answers. Only those answers can
cost extra in the second part, at most one call apiece. The discard count
is at most `max(0, |C| + g − K) = g − f`. A split can never save a call.

**Any legal group contains at most one interior greedy cut.** Otherwise it
includes an entire greedy group between consecutive such cuts, plus the
first row after that group. This contradicts longest-first packing, including
when some rows are empty.

Add the greedy cuts to an optimal grouping of cost `G`. The preceding two
facts bound the extra calls by `sum(g − f) = G − F`, where `F` is final
occupancy minus initial occupancy. Removing all remaining non-greedy cuts
can only help. Thus the greedy cost `H` satisfies

    G ≤ H ≤ 2G − F.

**Sharpness.** For `K=1, L=2` take singleton rows `a b₁ a b₂ a … bₘ a`
with fresh `bᵢ`. Greedy needs `2m+1` calls. The grouping
`a | b₁ a | b₂ a | … | bₘ a` needs exactly `m+1`, one per distinct ID.
Starting warm with `a` gives `2m` and `m`. More generally for any `K` and
`L ≥ 2`, fill the cache cold, then repeat the last ID until the length is
1 modulo `L`. Append `m` blocks, each consisting of `L−1` copies of a fresh
ID followed by the oldest ID as of block entry. That old ID is absent at
the greedy cut just before its use. Keeping each block intact pays only
for the fresh ID, giving `H=K+2m` and `G=K+m`. With `L=1` no grouping saves work.

## Exact extremes for 4,112 requests, K=16 and L=64

| Cold stream | Greedy H | Optimal G | Difference | H/G |
|---|---:|---:|---:|---:|
| Singleton cycle on 17 IDs | 81 | 80 | 1 | 81/80 |
| Worst over all fitting row shapes | 4,112 | 2,064 | 2,048 | 257/129 |
| Worst over singleton rows | 4,080 | 2,048 | 2,032 | 255/128 |

For any positive difference `d = H − G` the cache fills, so `G ≥ 16 + d`.
Since `H ≤ 4112`, this gives `d ≤ 2048` and `H/G ≤ 1 + d/(16+d)`.
For singleton rows each interior greedy cut adds at most the smaller side
of the split group. Its left side must evict the IDs before its right side
can miss them. The first 63 cuts can therefore cost at most 32 each and
the last cut at most 16, giving `d ≤ 2032`.

Both upper bounds are attained. Begin with a row of 16 distinct IDs.
Repeat 64 times a pair of rows, first 32 fresh IDs, then the 16 IDs from
the cache on entry to the pair followed by the first 16 fresh IDs.
Keeping each pair together pays only for the fresh IDs. Greedy cuts between
the two rows of each pair and pays for all 32 IDs again.

For the singleton extremum, repeat the initial row twice, retain 63 full
pairs and replace the final pair by 16 fresh IDs repeated in the same order
twice, then the 16 old IDs. Split every row into singletons. Greedy still
cuts each pair between its two original rows, losing 32 calls for each full pair and
16 on the last. In both constructions the proposed optimum achieves the
distinct-ID lower bound.

## Delivery and limits

`greedy.pack(rows, L)` yields each exclusive row stop and a fresh merged list.
It copies the first nonfitting row before yielding the preceding group.
A producer that already knows lengths can decide from the next size alone.
Time is linear in rows plus requests, with `O(L)` temporary ID references.
Outputs for early rows must be delayed. A consumer owed a result before
it supplies the next row generally cannot use this strategy. The bound
assumes scratch space within groups and says nothing about elapsed time.

There is **no constant weighted guarantee** for unrestricted positive
evaluation prices. In the cold `K=1` example charge `W` for `a` and one
for each `bᵢ`. Greedy pays `(m+1)W + m` and optimum pays `W + m`. Taking
`W=m²` makes their ratio unbounded. With prices in `[u,v]` for `u>0`, apply
the same split argument to the weighted optimum of cost `G_w`. It makes at
most `G_w/u` calls and each extra call costs at most `v`. Hence
`H_w ≤ G_w + v(G_w/u − F)`.

Run `python3 -B check.py` here with Python 3.10 or later and the sibling
[Q planner](../Q/boundaries.py). The checks enumerate every equality pattern
with at most five warm IDs and requests combined, all nonempty row shapes
on those requests, each compatible capacity through five and every feasible
limit through one more than the request count. They replay every legal
coarsening independently and compare with Q. Among 31,379 comparisons,
10,899 start warm, 536 have a greedy loss, and 239 have a positive loss
attaining the upper bound. A warm cache is presented to
Q using full prefix rows whose cold cost is known. Separate checks cover
empty rows, input reuse, prices, the tight families and all three table entries.

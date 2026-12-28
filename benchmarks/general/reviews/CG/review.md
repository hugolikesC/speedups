# A protected prefix cache can miss forever on four live owners

**This is a niche optimization.** Sharing a prepared sequence helps when a few stable input objects recur between unrelated scans. The default protection policy can keep two abandoned inputs forever, even when the active set would fit. Charging misses to the oldest protected entry fixes this failure without a timestamp per owner. Ordinary least recently used (LRU) replacement still needs fewer misses in the example.

## Transfer to ranked shortlists

Each request supplies immutable byte scores for 64 candidates and asks for the first n candidate indices in descending score order. Ties keep input order. A stable full sort produces the plan. Each prefix step returns the next ranked index. Varying n leaves the underlying ranking unchanged. This application tests preparation reuse and exposes the cost of wrapping an already available order in per-item callbacks.

The independent direct method sorts and slices. Rank LRU keeps five full rankings by byte value and two recently built shorter replies per owner. It returns the plan itself for a full request. A separate control uses the reviewed prefix algorithm with protection disabled but both reply slots enabled. All methods process the same requests in order, without future knowledge. The cached methods share the 128-byte and 96-item admission limits.

## The counterexample and repair

Warm owners A, B and C in that order, once at length 12 and again at 24 for each owner. They now fill all three protected positions. Repeat C, D, E, F for 32 cycles, alternating length 12 and 24 by cycle. The C hit resets the global counter before three consecutive misses can grow to 20. D, E and F continually displace each other from the two trial positions. A and B never return. After r cycles there are exactly 3 + 3r sorts. The failure persists for arbitrarily large r.

The repair in `PrefixModel` uses the same counter. On a hit, reset it only if the owner at the oldest protected position is hit or displaced by promotion into a full protected segment. Other hits leave the counter alone. Continue to reset on demotion after 20 eligible misses. Two warmup misses already count against A. Another 18 demote A and two more evict it. All subsequent requests hit.

For capacity C, protected limit P and miss threshold T, **at most PT + C eligible misses** occur after switching to any fixed set of at most C input identities. A stale protected owner has fewer than P older protected owners. Within T misses the oldest is hit, displaced or demoted. A hit moves that older owner behind the stale one in recency order. Promotions cannot put a new owner ahead of it in age. Thus all stale owners reach trial or leave within PT misses. Trial insertions follow existing trials. Another C misses suffice to fill vacancies and remove any stale trials. A full cache then holds only members of the fitting set. The bound excludes bypasses, fresh identities and larger sets. The default bound is 65 misses.

## Evidence

Sort counts include all preparation, including cold misses. The table uses fresh instances per row.

| Request pattern | Calls | Output positions | Direct | Rank LRU | Prefix LRU | Default | Repaired |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pinned owners | 134 | 2,412 | 134 | 6 | 6 | 99 | 23 |
| Five new owners after warmup | 126 | 1,548 | 126 | 8 | 8 | 67 | 65 |
| Two favorites amid scans of seven | 94 | 852 | 94 | 92 | 92 | 72 | 72 |
| One rare favorite amid 28 new inputs | 40 | 348 | 40 | 31 | 31 | 30 | 31 |
| Fresh equal copies | 32 | 448 | 32 | 1 | 32 | 32 | 32 |
| Tied rankings with changing lengths | 16 | 424 | 16 | 2 | 2 | 2 | 2 |

For the pinned trace the following costs use different units. Score comparisons came from the test interpreter's stable sort. Rank LRU made an additional 387 equality checks on at most 24,768 byte pairs.

| Method | Score reads | Comparisons | Steps | Reply slots written | Identity tests | List writes | Evictions | Promotions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct | 8,576 | 41,072 | 0 | 2,412 | 0 | 0 | 0 | 0 |
| Rank LRU | 384 | 1,835 | 0 | 216 | 515 | 506 | 1 | 0 |
| Prefix LRU | 384 | 1,835 | 144 | 216 | 515 | 506 | 1 | 0 |
| Default | 6,336 | 30,200 | 1,800 | 1,836 | 518 | 771 | 94 | 3 |
| Repaired | 1,472 | 7,021 | 444 | 516 | 518 | 565 | 18 | 103 |

The repair added 111 reset decisions on hits and one demotion. Each cached method peaked at 320 retained input bytes and 320 plan positions on this trace. Default held up to 156 additional reply positions, repaired and Rank LRU up to 180. Each sort also produces a temporary list and a plan tuple with one slot per score. Reply writes exclude plan slots. Counters omit allocator internals and reader-held memory. Comparison wrappers serve only to count work.

During browsing, default saved 20 sorts and 360 reply writes over Rank LRU, while making 468 step calls and 83 more list writes. Savings must pay for that work. The repair can evict a useful rare owner, costing one extra sort in the rare trace. It leaves the fresh-copy failure intact. Prefer direct slicing for one-use rankings, value lookup for repeated copies and ordinary LRU for quick transitions between fitting sets. No runtime improvement follows from these counts.

## Checks

Run `python3 -B independent.py` with Python 3.10+. The standalone model checks full tuples against an independent ordering by negative score and ascending index, including after cache destruction. The suite includes empty and bypass requests. Both `audit_target(Prefix)` and `audit_target(Prefix, 0)` matched the original class on all 446 requests and 6,134 output positions per setting, including 13 work counters, retention and policy state after each request.

# Sharing cycles across repeated actions

Use `candidate.make` with the supplied interval class as its first argument.
The class continues to own the array, ordinary range queries and edits.
The new cache serves repetitions of one absolute item position. It requires
deterministic transitions, immutable contributions and an associative,
ordered join with a two-sided identity. Only integer positions, counts and
states enter cache keys.

## Reuse across starting states

A singleton query gives the next state and contribution at the original
offset. Trace these edges only as far as requested. On the first repeated
state, designate it as the cycle anchor. Store the cumulative contribution
and endpoint of each prefix of a circuit. Walking backwards through the
trace computes each state's distance and ordered contribution to the anchor.
A new path that meets one of these routes can attach to it.

For example, suppose A goes to B, B to C and C to B, emitting a, b and c
respectively. Eight steps from A emit a, three copies of bc, then b. Eight
from C emit c, three copies of bc, then b. Both end at C. The initial walk,
whole circuits and final prefix must be joined in that order. This works
even when changing the order changes the answer.

Every entry state reaching the same anchor shares one table of circuit
products. For a power of two, double the half-length product. Otherwise
split the count at the midpoint of the smallest aligned power-of-two
interval containing its set bit positions. Join the high part followed
by the low part. This memoizes common groups of count bits across different
requests. For example, 45 and 46 both reuse 32, then need 13 and 14
respectively. The evaluator never needs multiplication on contributions.

## Costs and limits

For S states and n repetitions, a fresh trace uses at most min(S, n)
singleton scans. Discovering a cycle and evaluating the request costs
O(min(S, n) + log(n + 1)) joins or fewer. Once linked, a request reaching
the anchor uses cached products plus at most two joins for its ends.
Missing products still require up to logarithmic work. An exact cached
answer needs no callbacks. All bounds count operations on opaque values.
Large contributions, especially growing output strings, can dominate
both the memory and the work.

Unfinished walks retain up to S prefix replies per position in total.
A new short start that could displace them goes to the original binary
evaluator. This can duplicate scans across the two caches. There are up
to 256 exact multi-step replies per position. Each cycle can retain 232
products confined to individual four-bit groups of a 63-bit count and
512 larger products. The position limit is 8192 divided by S, rounded
down and clamped to 1 through 256. Full caches can be cleared in batches.
Any edit drops the affected positions even for unchanged values. Clearing
the engine drops both caches and preserves the current array.

## Reproducible callback counts

Run `python3 -B check.py /path/to/interval.py` with Python 3.10 or later.
Each cell gives scanned items and joins. Each row starts fresh except the
second and third, which continue the first 17-state cycle. The other rows
use a 257-state cycle. All answers were checked in full.

| Requests | Original | Candidate |
|---|---|---|
| One run of 2⁶³−1 steps | 17 / 1,074 | 17 / 120 |
| 64 different large counts and varying starts | 0 / 877 | 0 / 580 |
| Same 64 again | 0 / 835 | 0 / 0 |
| Lengths 1 through 64 from one start | 64 / 192 | 64 / 63 |
| Lengths 1 through 64 alternating two starts | 64 / 249 | 64 / 125 |
| Length 64 from each of 64 adjacent starts | 127 / 642 | 190 / 870 |

The last case exposes the cost of many overlapping walks that end before
a cycle. The counts exclude indexing, dictionary lookups, allocation and
eviction. Range-only workloads retain the supplied query algorithm.

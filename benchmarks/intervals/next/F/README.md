# Lazy interval summaries around shared midpoints

`candidate.make(base, items, scan, join, identity, *, width=128, states=1)`
uses the supplied `Interval` class as a fallback. It supports `query`,
`repeat`, `replace` and `clear` for valid calls with immutable data, pure
callbacks, exact concatenation in scan order and an associative join with
a two-sided identity. It omits argument validation and cache diagnostics.

## Reusing an overlap

A growing interval can keep the previous answer and append from its
outgoing state. When the interval grows leftward, scan the new prefix.
Reuse the middle only if that prefix reaches the original entry state.
Other multistate queries use direct scans or the supplied class. After
edits, long misses must cover at least one array length in aggregate
before constructing another fallback snapshot.

For one state, start with direct scans. Overlapping partial requests
can activate an index with blocks of `max(1, width // 8)` items. For
two or more complete blocks, the highest differing bit of the endpoint
block indices identifies a dyadic midpoint. Extend suffixes to its left
by prepending and prefixes to its right by appending. These disjoint
summaries preserve order without requiring an inverse.

A cold extension can scan eight aligned blocks together and leave seven
empty slots. A later endpoint inside that jump backs up to the nearest
filled slot and refines just the needed part. Once both sides are present,
the interior costs one join. At most two partial blocks finish the answer.

For B complete blocks, each scale h has at most eight midpoints sharing
at most `min(B, 8 * 2**(h+1))` slots. Summing over scales gives O(B)
storage including holes. Eviction can force O(B) reassembly. Fine and
coarse block summaries survive midpoint evictions.

Edits retire both granularities and truncate dependent sides. Two
consecutive batches changing only the same block isolate it as a separate
center. This costs up to B additional slots and one extra join. Dense
edits drop the index. Whole-array queries use a separate tree built on
sparse changes, with leaves of up to `width` items. The first edit batch
copies the backing tuple. Range and edge caches each hold up to 256 replies.

## Repeating a position

For up to 64 positions, follow actual transitions until a state recurs
or the count runs out. Paths entering a cycle share its ordered prefixes
and powers of its full contribution. Combine a path to the cycle anchor,
whole cycles and a final prefix. With S states and count c, cold work is
O(min(S, c) + log(c + 1)) for constant-cost operations. A request ending
before the anchor can still take linear work in c. Per position, storage
includes one step per reached state, up to 63 powers per cycle and up to
128 cached multi-step replies. Large contributions can dominate memory.

## Reproduce the work counts

```sh
python3 -B -bb check.py path/to/trusted/interval.py
```

Checks include ordered opaque traces, saved replies after edits, absolute
offsets and noncommuting permutations. Each row starts a fresh 4,096-item
sum. Triples count items passed to scans, scan calls and joins.

| Case | Supplied Interval | Candidate |
| --- | --- | --- |
| slide | 67328, 1027, 2048 | 10544, 1027, 1547 |
| extend | 33792, 263, 12 | 262, 256, 255 |
| churn | 12951, 81, 223 | 8519, 66, 166 |
| disjoint | 4096, 29, 28 | 4096, 8, 0 |
| strided | 769, 17, 46 | 769, 17, 44 |
| capacity | 3329, 97, 120 | 3329, 97, 252 |
| orbit | 31, 31, 1886 | 31, 31, 129 |

Slide shifts 512 windows of length 1,024. Extend alternates ends across
256 requests with five states and compatible entries. Churn changes one
position 16 times after two wide queries. Disjoint reads eight windows.
Strided and capacity cycle through two and twelve ranges respectively,
editing an unrelated position to invalidate exact replies. Twelve exceed
the eight-midpoint limit and cost extra joins even with all blocks cached.
Orbit repeats a single position for 2⁶³−1 steps on a 31-state cycle.

These counts omit Python dispatch outside callbacks, tuple slicing,
dictionary access, allocation and invalidation. More joins can outweigh
fewer scanned items. The counts do not establish elapsed time.

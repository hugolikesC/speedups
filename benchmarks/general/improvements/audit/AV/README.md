# When the last two coats erase every earlier edit

A layered color preview can have a long sequence of changing intermediate
values and a final pixel that never changes. A cache keyed by the intensity
entering each span may still recompute nearly everything. Checking whether
the last few operations force a unique answer gives a different shortcut.

## Independent checks

After reviewing the two source modules, run
`python3 -B audit.py trial.py improved.py` with their locations in that
order. The reference schedules printing and binding in separate passes,
builds literal lines for wrapping, and rounds each paint channel by checking
the remainder after division by 255. It recomputes each requested prefix
from the current items.

For each operation the audit enumerates every sequence of zero through
three items over four representative values. Each position receives every
possible replacement from that alphabet, a repeated write and a restoration.
Further examples force persistent changes across eight-item block boundaries,
partial reads, clipped leaves, interior line counts, large integer times,
fractional times before and after indexing, and independent channel edits.

| Operation | Jobs | Replies per method |
|---|---:|---:|
| Wrapping | 96 | 4,853 |
| Printing and binding | 97 | 4,725 |
| Painting | 98 | 4,796 |

Direct evaluation and the tree implementation matched all 14,374 reference
replies, including nested types and order. All 582 saved result tuples were
checked again after the other jobs. The two-coat probe also agreed on all
98 paint jobs. These finite checks cannot establish correctness for every
edit stream.

## A moving input with a constant final pixel

The example uses 256 dabs. An opaque gray base of intensity c is followed
by a transparent dab, 126 pairs of light corrections, and two coats of
RGB (23, 201, 121) at opacity 245. Each correction pair is white at
opacity 1 followed by black at opacity 2. A preview reads the whole stack
at c = 63, then after each unit increase through 127.

For c from 63 through 127 the white correction increases the intensity by
one. The black correction then subtracts one. Every aligned block after
the first therefore receives a different c on every read. Yet the two
corrections have disjoint individual fixed intervals, 128 through 255
and 0 through 63. Intersecting those intervals cannot certify the compound
identity. The first pair of each later leaf already makes its intersection
empty. The audit checks the two steps at all 65 intensities.

The changed base alters the first 16 states, forcing promotion on the
second read. Subsequent edits invalidate the leftmost path in each channel.
No other node has seen the new incoming intensity. All 32 leaves and all
31 internal nodes are visited in each channel for each of 64 indexed reads.

| Work derived from the traversal | Count |
|---|---:|
| Direct channel transitions, 3 × 65 × 256 | 49,920 |
| Tree method channel transitions, 3 × (256 + 16 + 64 × 256) | 49,968 |
| Indexed node visits, 3 × 64 × 63 | 12,096 |
| Point entries outside the six-node leftmost path, 3 × 64 × 57 | 10,944 |

These are structural counts for this implementation. They exclude fixed
interval checks, allocations, invalidation and release. The distribution
deliberately avoids repeated inputs. Repeating an earlier gray level can
recover cached entries, and the byte domain bounds the number of levels.

## Test the output end first

For a given target component x and opacity 245, the first coat brings any
input within 10 of x. The second leaves an unrounded error of at most
100/255, so nearest-integer rounding gives exactly x. No single coat is
opaque. All 65 final replies are (23, 201, 121).

The probe in `audit.py` tests the last two dabs on black and white.
Each channel is independent, nondecreasing in its input and bounded by
0 and 255. If the two output triples agree, every possible incoming color
is trapped between equal endpoints. This proof survives arbitrary earlier
edits. The probe remembers one pair of dabs and its test result, comparing
the actual pair at the requested endpoint on every eligible read.
An uncertified read uses the independent full fold.

The example required one test of four RGB transitions, 64 successful
reuses and no fallback transitions. Copying the initial 256 items, applying
64 edits, checking the suffixes and returning 65 answers still cost work.
For a near miss, two black dabs at opacity 243 leave white at intensity 1
and black at 0. The probe correctly declines reuse. At opacity 244 they
both reach 0.

A production version could test a short suffix before building or repairing
the tree, leaving earlier pending edits intact for later interior reads.
A failed test adds work and an often-changing suffix may never repay it.
The same endpoint proof applies to bounded monotone counters with saturation.
It requires equality of every observable component. Equal wrap columns,
for example, do not imply equal line numbers.

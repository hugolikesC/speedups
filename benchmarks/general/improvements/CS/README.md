# Share recurring failures across sources and keep the original scan moving

A filter returns one Boolean per record. It can reject on any failed rule.
A producer might repeat the same error for hours. A different kind of
repetition occurs when a large number of fresh producers fail the same few
expensive checks. The latter can defeat even a perfect lookup by source.

The benefit here is conditional. On three constructed streams of fresh
sources, sharing reduced the projected rule tests from 7,560 to 837 per
stream. On the eight generated jobs the total went from 59,382 to 59,479.
There is no evidence of a general improvement on those eight jobs.

## Decision procedure

The original source-local predictor uses one slot selected by the low
bits of the source ID. This version keeps the rival's exact source keys
and two rejection witnesses. A reserve hit promotes it. Both methods
retest each prediction on the current item. The extra mechanism learns
from searches that these predictions leave unresolved.

For k rules let B be the bit length of k. Start with an empty shared list.

1. After the source tests, alternate one original check with one shared
   check until a failure or the end of the shared list. Always start with
   the next original rule, beginning at position one.
2. If necessary, continue the original scan where it stopped. Record a
   failure's one-based position or mark this search as a pass.
3. Group these residual searches into blocks of 2B. On the second failure
   at the same position in one block, admit that rule if the position is
   at least B. Keep admission order. The first residual observation of
   the next block replaces the old evidence. Decisions made before step 2
   leave the block alone.

This combines two-hit admission with interleaved search. It treats depth
as a proxy for cost. A recurring failure at position two is already cheap.
One late failure is insufficient for admission.
Training on residual searches also keeps routine hits from one busy source
out of the shared list.

For example, a parts inspection system might check a sequence of dimensional
tolerances. Many short production runs may share a fixture that causes the
same two dimensions to be out of tolerance. A shared list can learn those
dimensions even when batch identifiers never repeat. This requires pure
checks defined on every item and an observable pass or fail decision.
It cannot promise the identity of the first defect.

## Exactness and costs

Every shared or local rejection comes from an actual violated rule. Each
admission needs two observations at one position, so the list has at most B
entries and B is at most k. Each pair advances the ordinary iterator once.
If no rejection occurs, the residual scan covers every remaining rule.
Duplicates are harmless. Each call has private state, emits one plain
Boolean per row in order and returns a tuple. Empty rules accept all rows.

Suppose the direct scan makes p tests on a record. Before it reaches the
same stopping point, at most min(p, B) shared tests and two source tests
can intervene. The bound is therefore p + min(p, B) + 2. This includes
unsuccessful predictions and repeated tests. A stale shared rule can
survive arbitrarily many early decisions, so its lifetime in rows is
unbounded. On searches reaching step 2 it can waste at most 2B probes
before expiry. With exact iterator lengths, the two searches that admitted
it already spent at least 2B ordinary probes in total.

There is also a transfer bound. Suppose fresh sources each violate exactly
one of s late rules, with s at most B and positions at least B. Each rule
needs at most two residual discoveries. Within 2s discoveries all repeated
rules are covered, and hits keep the evidence alive. For n rows this
requires O(sk + ns) tests, compared with order nk for fixed-order scans
when all failures lie in the final constant fraction near the end.
This count assumes exact iterator lengths and starts with empty state.

The worst case is O(nk) tests. Output takes O(n) space. The source tables
take O(u) entries for u distinct rejecting sources, with expected constant
lookup cost. Shared state takes O(B) entries. Group clearing costs O(B)
per 2B observations. Test counts omit table operations, iteration, state
allocation, output and release. Substring length and integer size can also
make individual tests quite different in cost.

## Specialized steps

For points the rival's inscribed disk can settle a pass before the reserve
check. With nonnegative offsets, take the minimum of c² divided by
a² + b², rounded down, over nonzero normals. If x² + y² is at most this
minimum, Cauchy–Schwarz gives a·x + b·y ≤ c for every plane. Zero normals
with nonnegative offsets impose no restriction. A negative offset disables
the disk. Its setup visits at most k planes.

For demands, two consecutive passes suspend prediction. Two consecutive
failures resume it, allowing recovery after a quiet opening. The rival
can switch permanently to a direct scan after its first eight rows.
The residual demand scan uses `all(map(le, ...))` on aligned iterators.
The number of values left identifies the rejected column on ordinary
CPython tuple iterators. The same calculation locates a phrase or plane
after a search. Iterator length hints only train predictions. An absent
or inaccurate hint cannot authorize rejection or omit an original check.

## Reproduction and limits

Pass the original trial module and the independent competitor module to
`check.py`, in that order, using Python 3.10 or later. It compares five
implementations with an independent full scan on 37 jobs and 7,031 rows
per implementation. It also projects rule tests from full sets of failing
positions, assuming exact iterator lengths. Disk construction and distance
tests are separate from the per-rule counts. The checks use no clocks.

| Generated job | Rival, seed 1 | Shared, seed 1 | Rival, seed 2 | Shared, seed 2 |
|---|---:|---:|---:|---:|
| Messages | 2,462 | 2,467 | 2,493 | 2,505 |
| Points | 975 | 975 | 950 | 956 |
| Demands | 2,338 | 2,363 | 2,321 | 2,371 |
| Mostly passing demands | 24,048 | 24,049 | 23,795 | 23,793 |

Each constructed cycle uses 120 fresh sources and 64 rules. For points,
rule i has coefficients (2i, −1, i² − 1). The point (j, j²) violates it
exactly when (i − j)² < 1, so only rule j fails. Distinct phrases and
single-column overloads give the same pattern in the other applications.

* Cycling through positions 62, 63 and 64 gives the rival 40 × 189 tests.
  The shared version spends 378 ordinary tests and three speculative tests
  on the first six rows. Each remaining cycle costs 2 + 4 + 6 tests.
* Cycling through the first eight positions costs 540 tests for the rival
  and 564 with sharing. The original order is already good.
* Two failures at position 64 followed by 28 at position two, repeated
  four times, cost 736 and 776. Here a promotion predicts yesterday's
  problem just as the traffic changes.
* A separate demand stream with 48 initial passes and later changes of
  bottleneck costs 1,101 and 1,005. It exercises the reversible switch.

Frequent acceptance, unrelated late failures and predictable individual
sources leave little work for sharing to remove. Extra training and lookup
costs remain even when the two methods make the same number of rule tests.

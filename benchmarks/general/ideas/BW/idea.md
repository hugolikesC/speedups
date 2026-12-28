# Reordering short-circuit checks with first-hit counts

Keep the original built-in operation on the main path. During a short prefix
of real requests, call it on consecutive **blocks** of rules until one
succeeds. Credit just that block. The answers already produced are final.
This exposes enough information to rank blocks and bound the effect of a
permutation without retrying the rows, evaluating all predicates or tracing
the built-in's inner loop.

## Contract

`scheduled(hit, rules, rows, price=..., fixed=...)` accepts a fixed tuple
of rules and a finite, sized iterable of rows. For every row and subtuple,
`hit` must return the Boolean OR of pure, total, independently evaluable
checks in the subtuple. Each check can depend on the row and its own rule.
A conjunction can use OR of failures. Check results may be arbitrarily
correlated. Empty tuples give False. Only the Boolean matters. Returning the
first matching rule, raising on some inputs or mutating state breaks the
contract. The result is the same list of Booleans in row order as `direct`,
plus an audit. Use positive integer sample size and block width, or leave
width automatic. Both budget inputs are nonnegative integers.

## A bound from partial information

Slice the tuple in order, keeping a possible short last block. Record the
number of rows first hitting each block on the first n rows. For a row
originally won by block i, write a and b for that block's old and new
zero-based starting offsets. Its original first success is at some internal
offset t. The new order must succeed by offset b+t. Thus **at least a−b
logical rule visits are saved**, even when another block also succeeds.
This can be negative. A complete miss saves zero. The bound is tight if
only that original block hits.

To maximize the summed lower bound, minimize the sum of new offsets weighted
by first-hit counts. For adjacent blocks i and j, putting i first costs
length(i) × wins(j) in cross terms. The reverse costs length(j) × wins(i).
Sort by decreasing wins per rule, preserving ties. This optimizes the bound
given those counts. A later rule matching every positive row can be hidden
behind many different early winners, so it need not find the best permutation.

If the ranking changes, collect another n rows in original order. Compute
the same bound D on this holdout using the proposed offsets. No candidate
replay is needed. If accepted, flatten the reordered blocks once. Both
paths then use the same single call per row. No updates or lookup tables
are needed on this path.

## When a built-in is cheap

Let m be the rule count, H the rows after both samples, Q the excess
primitive calls across the samples. A hit in block i adds i calls, a miss
adds the block count minus one. Sampling adds zero logical rule visits.
Charge X (`price`) visits per extra dispatch including block-loop overhead,
and F (`fixed`) visits for all other overhead, including setup, sampling
bookkeeping and reconstruction. Choose these allowances for the application.
The model accepts only if H × D / n > X × Q + F. This charges even the
sunk profiling cost. Rejection after sampling cannot recover that cost.
The projection assumes representative future rows and equal marginal visit
costs. Native prefix tests and substring searches can vary greatly in cost.

Automatic width first caps worst-case charges at one eighth of H × (m−1),
an optimistic ceiling on visits saved. Choose as many blocks g as fit
2n × (g−1) × X + F under that cap, up to m, and use width ceil(m/g).
Decline before sampling if even two blocks exceed the cap. This conservative
policy can miss gains. Explicit widths bypass the cap for comparison.
Short batches, single blocks and impossible fixed charges also skip sampling.

Setup uses O(m + g log g) work and O(m + g) additional references for g
actual blocks, plus at most 2n × g block calls. At width 8 below, a full
profile slices 128 rule references into 16 blocks, indexes 16 pairs, fills
two 16-counter histograms, sorts 16 keys and evaluates 16 offsets. Each hit
increments one counter. Acceptance copies 128 references into a new tuple.
The sample tables are then released. All paths store one output per row.

## Evidence

Run `python3 -B experiment.py` and `python3 -B check.py` on Python 3.10+.
Each trial compares full outputs. The diagnostic meter counts primitive
calls and separately reproduces the scalar short-circuit path for logical
visits. These are neither CPU instructions nor timings. The reusable method
needs no meter. The checks also enumerate 4,192 offset inequalities and
compare the ranking with exhaustive permutations for small histograms.

With 1,088 rows, 128 rules, n=32 and width 8, the direct path makes 1,088
calls. These trials set X=F=0 to expose the raw tradeoff.

| Task and primitive | Direct visits | Planned visits | Extra calls Q | Holdout D |
|---|---:|---:|---:|---:|
| Missing required fields, all over mapped indices | 113,628 | 31,196 | 776 | 2,576 |
| Routing records, str.startswith(tuple) | 119,578 | 45,850 | 828 | 2,304 |
| Topic mentions, any over mapped substring searches | 113,628 | 29,148 | 776 | 2,576 |

Four fields fail together on 14 of every 32 rows. Ranking by marginal
block counts promotes all four blocks ahead of two other failure patterns.
That alternative uses 41,236 visits and 480 extra calls, profiling only 32
rows. First-hit counts avoid rewarding the redundant blocks. On the topic
rows extra overlap saves 2,048 visits beyond the projected lower bound.

For the fields trial the break-even X is (visits saved − F) / Q. The
last column uses an illustrative F of 2,048. It describes deploying each
candidate, before any rejection policy.

| Width | Visits saved | Q | Break-even X |
|---:|---:|---:|---:|
| 1 | 93,056 | 6,620 | 13.75 |
| 4 | 88,832 | 1,616 | 53.70 |
| 8 | 82,432 | 776 | 103.59 |
| 16 | 69,632 | 356 | 189.84 |
| 32 | 59,392 | 152 | 377.26 |
| 64 | 59,392 | 64 | 896.00 |

At X=128, F=2,048, width 8 would need 40 more 32-row cycles after
profiling to cover its cost. Width 64 needs six. Automatic width chooses
64 on this 1,088-row batch and skips profiling at X=256. On the native
`str.startswith` task, the same automatic width at X=128 gives 95,002
visits and 52 extra calls. Its crossover rises from 71,680/828 ≈ 86.57
at width 8 to 22,528/52 ≈ 433.23 at width 64. These are sensitivity
examples. The conversion from built-in visits to elapsed cost requires
measurements on the target system.

## Failures and related methods

All misses keep 139,264 visits and waste 480 calls before the identity
ranking stops profiling. A shift to the first field in validation rejects
the change with D=−768 and 388 extra calls. A shift immediately **after**
validation defeats the policy. At width 8 the direct 7,708 visits become
32,284 plus 776 extra calls. Answers stay exact. Prefer direct evaluation
on unstable streams or when cost allowances are unavailable.

This draws on familiar short-circuit evaluation, database predicate
ordering, profile-guided optimization and adjacent-exchange scheduling.
The useful combination here is a one-winner histogram, a conservative
offset bound and a return to the original flat built-in operation.

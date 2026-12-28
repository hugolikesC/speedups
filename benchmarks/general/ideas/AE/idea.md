# Predict a rejection by its distance from either end

A batch may contain millions of distinct tests but only a few dozen active
ones per record. After two sufficiently deep rejections at a consistent
position, try that position first on the next similar record. Learn whether
to count from the front or back. A changing number of optional fields can
move a trailer without changing its distance from the end.

## Contract and algorithm

Create `p = Predictor()` once. `p.accept(context, active, ok)` returns the
conjunction of the current active tests, including true on the empty
sequence. Context is a readily available machine-sized integer such as
layout class. It can be zero. The active sequence must be immutable during
evaluation, with cheap length, indexing and iteration in the same order.
Checks must be pure, total and independent of evaluation order. Outcomes
may be statistically dependent. Return the Boolean for each record in input
order. An observable first error, exceptions or side effects preclude this
shortcut.

Use a fixed table of B slots indexed by context modulo B. Each holds nothing,
a pair of candidate offsets, or one chosen offset. No IDs, records, callbacks
or test results enter the table. With fixed integer depth K ≥ 1:

1. Bypass lists shorter than max(2, K). Otherwise read one slot.
2. Without a chosen offset, scan normally. For a rejection at zero-based
   index j of length n with j + 1 ≥ K, remember (j, j − n). If the previous
   pair agrees on one coordinate, use that coordinate on subsequent rows.
   Break ties toward the nearer end. A pass or shallow rejection clears
   the slot.
3. Resolve a chosen offset against the **current** length. Probe only a
   valid position beyond the first, subject to an optional cheap veto.
   If it rejects, return false and keep the offset. Otherwise clear the
   slot, scan in order skipping only a test that already passed, and do
   not train on this row.

Any rejection suffices. Without one, all positions have passed exactly once.
Even two identical items at different positions are separate tests. Stale
offsets, aliases and reordered lists cannot change the answer.

## A bound on making things worse

Let C be the number of direct calls on any prefix starting cold. A passing
probe after the direct first rejection adds one call. Count these events as E.
Every other passing probe adds zero. A rejecting probe saves r − 1 calls if
the direct first rejection would be at one-based rank r, even when another
test also fails. Let S sum these savings. Actual calls are C − S + E.

Each extra call consumes a chosen offset. Creating it required two distinct
ordinary scans of at least K calls each. Neither can finance another extra
call because a miss clears the slot without retraining. Together with the
missed row's own first call these are disjoint groups of at least 2K + 1
direct calls, even with collisions. Thus **E ≤ floor(C / (2K + 1))**.
This excludes setup and bookkeeping. For K = 8 the repeating direct ranks
8, 8, 1 at fixed length attain the bound.

For additive costs with a known positive floor m per test, the same relative
bound holds if every speculative test costs at most m. A hit then costs no
more than the first direct call, and each excess costs at most m. The example
veto uses this for *bytes offered* to a numeric check with a four-byte floor.
There is no general elapsed-time bound.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` here on CPython
3.10+. Each row below covers a separate 240-record stream with seed 1.
Every policy sees the same active sequences. The harness compares complete
ordered lists of (recycled ticket, Boolean). The eager control uses the same
eight buckets, immediately predicts from the nearer end after a rejection
beyond the first position and can retrain on a miss. The learned policy
uses B = K = 8.

|Stream|Active tests|Accepted|Direct calls|Eager calls|Learned calls|Probes / stops|Extra|Slot writes|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Numeric cells|8,564|30|8,018|2,172|2,916|178 / 157|0|79|
|Disc clearance|8,568|11|5,334|4,817|2,047|175 / 156|6|82|
|Calendar conflicts|8,539|40|6,506|3,529|3,318|156 / 130|0|100|
|Shuffled failures|8,564|0|4,307|4,333|4,310|3 / 0|3|224|
|All pass|8,479|240|8,479|8,479|8,479|0 / 0|0|0|
|Ranks 8, 8, 1|3,840|0|1,360|880|1,440|80 / 0|80|240|

The application streams interleave four classes, use 28–43 active tests
and issue fresh test labels. They deliberately model persistent errors.
A malformed import cell often recurs near the end. Disc overlap often
recurs at a fixed front index despite varying list length, sometimes with
another earlier collision. Calendar requests switch from front-relative
to back-relative conflicts halfway through. Eager reuse wins on cells.
Random failures with all contexts colliding give no useful locality.

A costly counterexample replaces the eighth test on each third cycle row
with a valid 4,096-byte cell. Learned checks receive 333,120 bytes versus
5,440 direct. An even less visible failure occurs when both the first and
eighth tests reject after two training rows. All 238 probes stop, yet the
large eighth cells raise bytes from 1,016 to 974,912 at **254 calls either
way**. The length veto restores the direct volumes with 80 and 1 vetoes,
respectively. These are input lengths, not measured memory traffic.

## Costs and scope

The caller already has the sparse active sequence. Building it from dense
input costs a separate scan or index, which may dominate. The generator
creates one item per active test. Only the verification harness saves output
history. Initialization costs B empty slots. Prediction needs at most B
pairs of offsets. The diagnostic counters grow logarithmically in bit length
and can be omitted. Each example has 240 admission length checks and 240
modulo lookups per predictor. The program counts slot writes,
candidate pair allocations, two-coordinate comparisons, promotions,
invalid positions, gate calls, vetoes, probes and early stops. Ordinary
visits equal calls minus probes. A passed probe uses up to two index ranges.
Worst-case row work is linear. No table sweep or ID lookup is needed.

At common test cost c, saved work c(S − E) must exceed initialization,
lookups, updates, gate work and extra indexing relative to a direct loop.
Cheap arithmetic, short runs and frequently shuffled positions can erase
the benefit. Use direct order when locality or test cost is low.

This combines familiar short-circuit predicate ordering, temporal coherence
in collision tests, direct-mapped prediction and admission after repeated
observations. The bound depends on withholding retraining after a miss.
No novelty claim is made.

# Periodic frames in strip layout

**This is a niche optimization.** The proof and the reported two-in-three
crossover held against the specified built-in baseline. The crossover depends
on the baseline. A fused Python loop uses fewer logical operands even on
perfect repetitions with period greater than one. Native comparisons can still
be cheaper than Python additions. These tests establish no elapsed-time ranking.

## Transfer and competing baseline

A layout engine receives a dense strip of unsigned byte advances. Each right
edge moves by the advance minus fixed overlap. Return the final cursor and
the sum of right-edge coordinates, the numerator of their mean. Eight columns
per row give a period hint from the format. Frames are materialized equally
for all methods. Overlap changes between frames and each final cursor starts
the next frame. This use requires aggregate positions. Emitting individual
coordinates would still require per-item work.

For n bytes, the independent loop advances a running total and adds that
total into a second accumulator once per byte. It corrects the two moments
for initial position and overlap after the loop. This reads n source bytes
and consumes 2n reduction items. The built-in baseline consumes 3n items,
including two visits per source byte and one per prefix sum.

Using the reviewed convention, add two operands per pair offered for
validation, including both endpoint tests. This is an upper bound on a
failed native comparison. For p > 1 a perfect jump costs
`2(n-p) + 3p = 2n+p`. It offers 2n source-byte operands including the
representative folds. Its advantage over 3n comes from avoiding intermediate
sums. The one-pass competitor does not pay a separate endpoint pass.

## Protect the last row

Write n = qp + r. The improvement always holds back p+r bytes and verifies
only the first q−1 complete rows with the same shifted comparison. It needs
at least two rows left and by default 128 potentially skipped bytes. On a
mismatch it reduces the full input. On a hit, fold one row from zero to
obtain change D and charge A. For k = q−1 rows starting at x the charge is
`kA + kpx + pDk(k−1)/2`, since row starts differ by D. Fold the remaining
bytes literally at x+kD. No assumption about those bytes affects exactness.
Volume mode uses the direct sum.

An accepted frame costs `2n + 2p + r` operands. For p > 1, relative to an ordinary
jump, the premium on pristine inputs is p+r. When the only misses are
full-offer footer defects, peeling wins in this model above a miss fraction
of `(p+r)/(3(n-p))`, before fixed overhead. Last-byte defects instead
trigger cheap edge rejection. Choose peeling for formats with a variable
footer. Prefer direct reduction when interior edits are common.

Both probes start cold on every frame with one supplied period, no search,
no index and no cache. Each pays a size guard, up to two edge comparisons,
then at most one native comparison using two views. Peeling also calculates
a row boundary. On a hit it uses two additional views and two folds. The
original uses one additional view and fold for complete rows or two of each
with a partial row. Each miss uses one full fold. Both use constant extra
objects, no copied payload and constant additional integer operations whose
cost depends on bit lengths. The fused loop performs n Python iterations.
All return one pair per frame. Test counters and saved histories are separate.

## Results

Each row totals 12 frames of 1,024 bytes at p = 8 except the partial case
with 1,027 bytes. Lower counts mean fewer offered logical operands.

| Input | Built-in | Fused | Jump | Peel |
|---|---:|---:|---:|---:|
| All exact repeats | 36,864 | 24,576 | 24,672 | 24,768 |
| Eight exact, four penultimate edits | 36,864 | 24,576 | 36,864 | 24,768 |
| Every penultimate byte edited | 36,864 | 24,576 | 61,248 | 24,768 |
| Every last byte edited | 36,864 | 24,576 | 36,912 | 24,768 |
| Partial row, penultimate edit | 36,972 | 24,648 | 61,428 | 24,876 |
| Edit two bytes before protected row | 36,864 | 24,576 | 61,248 | 61,056 |

On the penultimate edits, jump offered 12,192 pairs and consumed 36,864
reduction items. Peeling offered 12,096 pairs and consumed 576 items.
It needed 48 views and 24 folds versus 24 views and 12 folds.

An adverse sweep edited each possible position once across 1,024 frames.
Jump accepted zero and peeling accepted only eight. Offered operands were
5,218,380 and 5,177,868 respectively, against 3,145,728 built-in and
2,097,152 fused. Early mismatches can make actual comparison work lower.

Run `python3 -B independent.py` standalone. Append a directory containing the
reviewed `experiment.py` to compare its `jump` as well. All 8,194 small binary
cases across both charge modes agreed with literal stepping. All 1,096
ordered frame replies agreed after later calls. No correctness failure found.

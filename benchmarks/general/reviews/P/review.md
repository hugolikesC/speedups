# Updating periodic counts in either direction

This is a **niche optimization** for periodic counts. On one polling
trace it cuts 14,329 working-array writes to 716 against an index that
already shares all divisions and recognizes unchanged groups. Both
still produce 29,812 tuple positions. Large jumps erase the write saving.

A scheduler preview asks how many releases of each job should have
occurred by an integer tick `x >= 0`. Jobs need no live execution. The
answer for a job with period `p > 0` and first release `1 <= f <= p` is
`(x + p - f) // p`. In particular the first release counts at tick `f`.
The viewer returns the entire immutable tuple in input order, even when
jobs tie, the user scrubs backward or the same board is requested twice.
The schedule is frozen. A schedule change requires constructing a new board.
Every implementation builds a board only on demand. Its most recent
tick and answer stay available across intervening calls to other boards.
Older returned answers remain valid, but the index keeps only the latest.

This is a difficult transfer for a method that proves stable source
intervals by working backward through a pipeline. Each pipeline now
has just one floor operation. Some workloads change the whole result
on every step. Others change only a single row but still require a fresh
tuple.

## Rivals and exact improvement

* `direct` runs one floor per job on each cache miss.
* `proof` is a favorable specialization of the interval method. If
  `q, r = divmod(x + p - f, p)`, the exact validity interval of the
  result is `[x-r, x-r+p)`. No trace is needed. Intersect intervals for
  every eight rows and again across the board. Only failing groups need
  row probes. `auto` adds two direct pilot demands, requires at least
  three quarters agreement to invest on the third demand at a changed
  tick, and retires after two successive changed ticks affecting more
  than half the rows. Each row is monotone and its validity region is
  already maximal. Repeating the current tick bypasses all these decisions.
* `shared` groups jobs by period. It computes one quotient and remainder
  per distinct period and skips any group whose exact result is unchanged.
  It refreshes changed groups by scattering just two values, with no
  per-job division or phase comparison.
* `delta` uses the same directory, then changes only rows that crossed
  a release boundary, even on reverse seeks.
* `uniform` tests a stronger closed form on evenly staggered jobs with
  `p = n` and first releases in order from 1 to `n`. A single division
  and two tuple runs suffice. This also describes equal-share allocation
  with ties resolved in row order.

The shortcut generalizes to a group whose outputs each advance by one
exactly once per cycle in a known order. For a group of size `m`, counting
sort the job IDs by first release. Store the number `rank[r]` of phases
at or below each residue `r`. With `q,r = divmod(x,p)` and `k = rank[r]`,
the first `k` jobs in phase order have `q+1` releases and the rest have
`q`. The sum `T = q*m + k` is a position in a repeating sequence of job IDs.

All counts move in the same direction. Equal sums thus prove identical
vectors. Let `d` be the absolute difference between consecutive sums.
For `0 < d < m`, each crossed ID occurs once. Add one at indices
`[k-d, k)` when advancing. On rewind subtract one at `[k-m, k-m+d)`.
Both ranges lie inside `[-m, m)`, so Python's negative indices handle the
wrap. Only the old sum needs saving. For `d >= m` every row changes,
so regenerate both runs directly. This bounds work even for very large
jumps. The ID array restores the requested output order.
Ties move together. The sum argument would be unsound for independently
changing job parameters.

This combines familiar techniques from counting sort, periodic event
scheduling and incremental view maintenance. The useful transfer is
to keep the ordered boundary crossings alongside an exact change test.

## Reproduction

Use integer pairs in output order and keep them fixed for the life of
the board. The counter records work across reads.

```python
from collections import Counter
from independent import Board

work = Counter()
board = Board(((5, 1), (5, 2), (5, 2), (5, 4)), "delta", work)
old = board.read(12)
assert board.read(3) == (1, 1, 1, 0)
assert old == (3, 3, 3, 2)
```

Run `python3 -B independent.py` on Python 3.10 or later. Inputs are
generated independently with seeds 15173 and 80641. The verification
enumerates 354 four-job phase assignments for periods 1 through 4 and
25,114 ordered pairs of times. It separately checks empty pages, an
empty board, duplicate requests, out-of-order revisits and saved results
using explicit release ranges. Mixed periods include a jump to `10**30`
and back. Every method returns full ordered answers for comparison after
the replay. A separate pass counts unequal cells between successive
reference replies. Both `proof` and admitted `delta` must exactly match
these counts, including initialization, and must materialize only the
tuple slots needed when a board first appears or changes.

## Work per stream

Each regular stream requests two 257-job boards over 96 ticks. The
pages alternate between `(0,0,1,1)` and `(1,0,1,0)`. This gives 384
ordered board requests, 192 exact hits and 192 remaining evaluations per
method. Periods are 300, 600 or 900 with random first releases. Polling
advances by 1 to 3 ticks. Scrubbing seeks within a 180-tick window. Leaps
exceed every period. A burst inserts two 1,800-tick advances just after
the initial three samples. Sparse uses 257 distinct periods starting at
5,000. Cold ends after the first page. Uniform asks for one board twice
per tick over 96 consecutive ticks.

The five middle columns count individual job results computed or
assigned, including initialization. The last two show division calls
and output tuple positions for `delta`. These are work counts for seed
15173. The units have different costs and should stay separate.

| Stream | direct | auto | proof | shared | delta | Divisions | Tuple slots |
|---|---|---|---|---|---|---|---|
| Poll | 49,344 | 1,740 | 716 | 14,329 | 716 | 576 | 29,812 |
| Scrub | 49,344 | 7,953 | 7,077 | 46,270 | 7,077 | 576 | 48,573 |
| Leap | 49,344 | 49,344 | 49,344 | 49,344 | 49,344 | 576 | 49,344 |
| Burst | 49,344 | 49,344 | 1,743 | 15,270 | 1,743 | 576 | 30,583 |
| Sparse | 49,344 | 1,561 | 533 | 49,344 | 49,344 | 49,344 | 49,344 |
| Cold | 514 | 514 | 514 | 514 | 514 | 6 | 514 |
| Uniform | 24,672 | 864 | 352 | 24,672 | 352 | 96 | 24,672 |

Seed 80641 gives 705 versus 13,487 working-array writes on poll and
6,685 versus 45,819 on scrub for `delta` versus `shared`. Both allocate
30,840 and 48,059 tuple slots respectively. In both seeds `proof`
matches every admitted `delta` row count, using one `divmod` per such
row and additional interval maintenance.

## Costs and counterexamples

* Discovery reads jobs in input order, grouping them by period. For
  `n` jobs, `g` distinct periods and period sum `s` over distinct
  periods, stop when `4g > n` or `s > 8n`. This is a space and sharing
  heuristic. Each visited job costs a dictionary lookup and each
  accepted job appends a temporary pair. The two normal boards cost
  514 visits, six period groups and 9,794 setup writes. Per board
  these writes are `2s + 4g + 5n` for rank initialization and prefix
  sums, frequency and placement passes, ordering, group records and
  working storage. Persistent arrays hold `s + 2n` positions plus
  group records and the last tuple. Sparse rejects after just one
  lookup per board, then falls back to direct. Here `proof` wins with
  533 rows, 936 interval probes and 5,140 output slots.
* Both indexed methods pay the same setup, one division with remainder,
  rank lookup and sum test per group per changed tick, and one saved
  sum per changed group. On poll each saves 164 sums. The 13,613 avoided
  row assignments must pay for 158 distance calculations, extra dispatch
  and 202 read-modify-writes in place of plain assignments. Scrubbing
  saves 39,193 assignments at 533 distance checks and 6,563 increments.
  Leaping saves zero and adds 570 distance checks. Cold pays the full
  setup without a second changed tick. Against direct, division savings
  and avoided tuple creation must also cover discovery and construction.
* On poll `proof` initializes 1,094 storage positions, performs 5,529
  interval probes, saves 716 leaf intervals, visits 5,919 interval
  inputs to write 380 intersections and accumulates 400 temporary IDs.
  The adaptive pilot compares another 514 cells when used. A burst
  permanently retires both adaptive boards before the remaining 91
  small advances. It does every direct row plus maintenance while
  eager proofs need only 1,743 rows. Two large jumps give a poor
  forecast of the rest of the stream.
* Uniform's dedicated two-run control validates 257 jobs once and uses
  96 divisions with zero per-job update loops or calendar setup. It
  emits the same 24,672 slots plus 24,415 temporary run positions.
  There is no general reason to prefer a directory over that formula.

The printed counters separate floor-only calls from `divmod`, job
updates from tuple materialization and cache decisions from maintenance.
Direct generates each job straight into the answer. Adding its row and
slot counts would double-count that path. Counts omit interpreter
bookkeeping, common page assembly, reference reclamation and verification.
On an admitted board `delta` visits every period group and only changed
rows, plus a full tuple copy whenever the result changes. This counts
arithmetic operations independently of integer bit length.
With cheap jobs and even one row changing every tick, returning fresh
flat tuples keeps linear output work. No elapsed-time claim follows.

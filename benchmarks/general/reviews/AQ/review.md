# Periodic replay on maintenance calendars

**This is a niche optimization with a reusable proof.** Exact replay can
eliminate most transitions when a long run already exists and a small
state recurs. Repetition of the action alone is weak evidence. On the
same 4,096-day horizon the reviewed method used 15 calls for weekly
inspections and all 4,096 for a 31-day inspection cycle. It also lost
to direct evaluation on a countdown, adding 456 equality tests and nine
checkpoints with no skipped work. No runtime measurements were taken.

## Transfer and controls

The independent application produces an ordered maintenance log and a
signed operating cost. Its state is the weekday and days to inspection.
An action sets the next inspection interval and an optional daily label.
A weekend emits S before any inspection marker I! on the same day.
The tally and bytes never influence future decisions. The input already
specifies the duration of a policy. Grouping raw daily records into
runs would add a visit per day and up to one comparison per boundary.

Run `python3 -B independent.py` with Python 3.10+. The standalone reference
implements the reviewed checkpoint schedule. I also supplied the inspected
original jump function to `main` and compared its full replies and all its
work fields with this implementation. No discrepancies appeared.
All paths consume one-pass runs and start from the same state and tally.
Checks retain replies across later calls, compare all ordered bytes, and
verify callback, scratch and replay bounds.

* Direct runs the calendar once per day.
* Table maps a hashable state to position, tally and byte offset. It keeps
  at most min(512, floor(n/9)) entries per run, including the initial
  state, with a final lookup at capacity. The table is discarded after
  discovery. It needs consistent hashing and pays for inserts and teardown.
* Calendar uses domain knowledge. For countdown c and interval m, the
  transient has length max(0, c - m). The period thereafter is m when
  divisible by seven and 7m otherwise. This control requires no state
  comparisons. It declines unless eight further copies fit.
* Split and retry use the general search below. All searches commit their
  probes, use identical 4 KiB tile and write guards, and finish the tail
  directly. No search accumulates history between runs.

## One improvement to discovery

Let H = floor(n/9) for an eligible run n >= 64. Use the original doubling
checkpoints through floor(H/2) steps to catch short cycles. If still
searching, let W be the largest power of two at most H. Set

```
A = max(W, floor((n + 1)/10)) - 1
K = floor((n - A)/9)
```

Commit ordinary steps up to A. Save state, tally and byte offset there.
Compare against this checkpoint only at distances floor(K/2)+1 through
K. Since floor(H/2) <= A < H and K <= H, at most H comparisons are made.
For every period p <= K already active at A, the largest multiple of p
at most K exceeds K/2. This guarantees a match, possibly at a multiple
of the shortest period. The search needs one checkpoint at a time.

**Coverage.** Every original checkpoint j is at most W - 1, hence at
most A. Equal states after j and j+d imply equality at the same lag
from A by determinism. Ordinary matches have d <= j+1 and j+d <= H,
so d <= floor((H+1)/2) <= K since K >= floor((8H+1)/9). An extra
endpoint match has d = W and n >= 10W - 1. In that case A+1 equals
floor((n+1)/10), at least W, and K >= A+1. Thus split detects a state
recurrence whenever the original search does. This does **not** guarantee
an equally early match, a minimal period or an acceptable tile.

For any matched lag d, determinism also repeats its signed contribution
and exact byte suffix. Replay only whole copies. If a rejected block has
even d and even byte count, retry spends one unused comparison, when
available, at d/2 further steps from a fresh checkpoint. Equality there
certifies the smaller block. Failure merely commits those steps. A late
match leaves at least eight copies. With or without retry, an accepted
late jump costs fewer than A+2d calls including the tail, at most
7A/9+2n/9 < 25n/81. An accepted early jump uses at most H calls.

## Evidence and tradeoffs

Solver calls per 4,096 days follow. The final column counts equality
tests for the original and retry searches. The table uses hash operations.

| Calendar | Original | Table | Split | Retry | Calendar rule | Tests, original / retry |
|---|---:|---:|---:|---:|---:|---:|
| Weekly | 15 | 8 | 15 | 15 | 8 | 14 / 14 |
| Every 31 days | 4096 | 407 | 841 | 841 | 407 | 456 / 240 |
| First due on day 400, then every 31 | 4096 | 4096 | 841 | 841 | 624 | 456 / 240 |
| Every 19 days | 505 | 239 | 904 | 904 | 239 | 388 / 289 |
| Every 73 days | 4096 | 4096 | 4096 | 4096 | 4096 | 456 / 432 |
| First due after horizon | 4096 | 4096 | 4096 | 4096 | 4096 | 456 / 432 |
| Every 19 days with a label | 505 | 239 | 4096 | 904 | 239 | 388 / 290 |
| Every 34 days with a longer label | 4096 | 4096 | 4096 | 4096 | 4096 | 456 / 262 |

For period 217 the original last checkpoint is day 255. Testing ends
at day 455, before day 472, and the added lag 256 misses. Split uses
A = 408 and K = 409, tests lag 217 and skips 3,255 steps. With the
delayed first inspection, the table exhausts 455 inserts and 456 lookups
before the first repeated state. Retry uses nine marks, 240 comparisons,
one tally multiplication, 76 tile bytes and 15 replay writes covering
1,140 of the 1,410 output bytes. Raising both the table and lookup
limits to cover 586 transitions would also detect this recurrence.

On the labeled 19-day policy, split finds 266 days instead of 133.
The 4,360-byte block exceeds the tile limit. One further test recovers
a 2,180-byte block but still costs 399 more calls than the original.
The 34-day policy emits 5,080 bytes per 238-day cycle. Its half-cycle
fails the state comparison. For 256 short input records all methods
execute every one of 512 steps.

The finite grid crosses 12 run lengths with 17 transient lengths and
21 periods. Over these 4,284 cases, direct used 497,301 calls. The
original used 321,653 calls and 46,175 equality tests with 860 jumps.
Retry used 223,213 calls and 37,519 tests with 1,618 jumps. Table used
243,185 calls and 42,903 lookups with 1,265 jumps. This grid stresses
search boundaries and gives no estimate of real workload frequencies.

Each search pays one eligibility guard per run and one plan per eligible
run. The printed marks include saved tally and output offsets. Each
ordinary call adds a delta and appends a fragment. Each accepted replay
scales the period delta and appends the reported bytes in bounded tiles.
All paths append the full output and copy it once to immutable bytes.
Break-even requires avoided callbacks, additions and per-fragment writes
to outweigh discovery, bookkeeping, table costs if any, and tile work.
State comparison and hashing costs can vary. Allocator movement and
counter instrumentation are outside the logical counts. In particular,
materializing B bytes still takes at least linear work in B.

The method draws on standard cycle detection with doubling checkpoints,
first-visit tables, and composition of deterministic transitions. The
interval of tested multiples changes discovery while retaining the
same replay contract. No novelty claim is intended.

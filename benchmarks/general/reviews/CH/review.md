# Testing early rejection on interleaved image strips

**Verdict — useful in a narrow setting.** A recent sequence of rejecting checks
can predict the next one when position changes smoothly or repeats. A bound
against source order gives little protection against a good alternative order.
All numbers below count work on synthetic inputs. They cannot establish a
runtime win for cheap word comparisons.

## New application and competitors

Keep every completely blank strip from a stream of 16 × 64 monochrome
strips. One predicate checks whether one packed row word is zero. Each frame
contains eight strip identifiers in shuffled order. A moving pixel can change
speed, disappear or light a neighboring row too. Separate families blink
between two positions, cycle through the last three or five, or choose
independently among the last four. No outcome labels or future frames enter scheduling.
The strip identifier is an input field available to every keyed method.

- **Direct** checks words from the top. **Reverse** starts at the bottom.
- **Two** specializes the original two remembered vetoes to unit costs.
  Its first check stays fixed. A comparison with the original implementation
  matched every callback in order on 20 streams.
- **MTF** maintains a full linked permutation per identifier. Each rejection
  moves that predicate to the front in at most three link writes, with no
  linear search or list shift.
- **Follow** keeps the four latest observed rejection indices per identifier.
  Predict the successor of the most recent matching index in this history.
  With no match, continue the last displacement modulo the number of checks.
  With only one observation, predict that same position. Accepted rows leave
  the history unchanged. **Last** and **Step** use horizons zero and one to
  isolate simple recency and constant displacement.

The short history was chosen after exploratory seeds 41 and 97 showed that
remembering successors indefinitely could preserve stale motion. The reported
runs use fresh seeds 271 and 613, with the same four-entry history on every
family. No method switches to a competitor after observing the results.

## Actual word checks

Each seeded total covers two separate cold starts of 128 frames. The tight
case is a single deterministic stream.

| Family | Kept / rows | Direct | Reverse | Two | MTF | Last | Step | Follow |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| drift | 111 / 2048 | 70536 | 68566 | 70193 | 81025 | 70418 | 18406 | 19306 |
| blink | 0 / 2048 | 102912 | 30208 | 100906 | 5646 | 103926 | 103044 | 4412 |
| cycle | 0 / 2048 | 129025 | 4095 | 61847 | 9044 | 129700 | 86692 | 5449 |
| five | 0 / 2048 | 126976 | 6144 | 93762 | 14860 | 127380 | 51834 | 51834 |
| noise | 0 / 2048 | 128081 | 5039 | 75593 | 9000 | 98320 | 112961 | 105880 |
| tight | 1 / 899 | 1090 | 57408 | 1090 | 1218 | 1218 | 1218 | 1218 |

Follow wins the blink case even against MTF. On drift, the original Two
saves just 343 checks, while Step is the best of the tested methods. Once
the cycle exceeds the four remembered positions, Follow loses its recurrence
advantage. The reverse control was added after observing the concentration
of rejections near the end. It uses one fixed order on every case, including
the front-heavy case where that choice is expensive.

**A family with unbounded loss relative to a static order.** Place exactly
one nonzero word uniformly and independently among the last four of m ≥ 5
positions. Given any past history, one predicted index has probability at
most 1/4 of finding it. A miss costs at least m − 3 calls in source order.
Hence Follow averages at least 3(m − 3)/4 calls. Two can cover at most half
the outcomes with its two probes, so its lower bound is (m − 3)/2. Reverse
averages 2.5. These bounds concern the independent distribution. The noise
row is one finite synthetic test.

## Reusable policy and guard

`predict(rows, checks, key, slots, horizon=4, q=8)` consumes input once and
returns the accepted objects in order, including duplicates. Use a fixed
sequence of pure, total Boolean checks and a cheap pure key in
`range(slots)`. All checks must be callable independently. There is no
ordered error or side effect to preserve. Only unit callback costs are
covered here. The history length must be a nonnegative integer, q a positive
integer. Rejection history stores **observed** indices, which can differ from
the first nonzero row when several rows are lit.

Credit starts at zero and is shared across keys. At full credit q, try the
predicted check first unless it is already first. A rejection ends the scan
after one call and keeps credit full. Otherwise evaluate in source order,
skipping the passed probe. On this path direct cost D is known. The sole
possible extra call E = 1 occurs if the probe passed and a lower index
rejects. In every other case E = 0. Update credit to
`min(q, credit + D − qE)`. This preserves nonnegativity because a probe
requires q credits. On a probe rejection, E = 0 and D ≥ 1, so keeping
credit full satisfies the same rule. Summing over any completed prefix gives
`q × sum(E) ≤ sum(D)`. Thus predicted work is at most (1 + 1/q) times
direct across all keys, with no separate guarantee for a single identifier.

The 899-strip test warms the guard with a blank and two rejections at zero.
Each repeating block then has one rejection at position one and six at
zero. Follow spends 9 calls per block against 8 direct. The finite warmup
cost vanishes as repetitions grow. This reaches the prefix bound in the
limit.

## Accounting and replay

Run `python3 -B independent.py` with Python 3.10+ for the full counters.
No training pass is used. The script counts predicate calls, initialized
array entries, key lookups, persistent slot reads and writes, per-record
credit decisions, probes, fallback positions and stride extrapolations.
The slot counts exclude scalar locals and test instrumentation. A fallback
position can include a skipped probe. Probes already count toward calls.
For horizon h, memory beyond the output is O(slots × (1 + h)), and history
search takes at most h ring reads per rejection.

On drift, Follow saves 51,230 checks over Direct. Across the two runs it
initializes 96 entries, looks up 2,048 keys, reads 11,568 slots, writes
5,811, makes 2,048 budget decisions and 1,888 extrapolations. It probes
1,975 times and visits 17,580 fallback positions. Savings must pay for this
scheduling and any locality cost. Step also saves 900 checks over Follow
on drift with less state. For cheap packed words, native equality, a mask
computed when writing the strip, or a static order may be preferable.
The guard protects neither elapsed time nor regret against MTF.

The harness compares every retained event and its identity to a direct
blankness oracle, rechecks saved lists after subsequent runs, prohibits
duplicate probes of any check on one event and verifies every guarded
prefix. These are synthetic streams. The method combines established
move-to-front comparisons, recency, successor and stride prediction with
credit accounting. No novelty claim is made.

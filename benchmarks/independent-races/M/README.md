# Peak demand from chronological logs

How many units of equipment were in use at once? A session holds one unit from admission up to, but excluding, its release. At a tied timestamp releases take effect first. The answer is one integer.

The input consists of two complete chronological logs from the same clock. They cover a period that begins and ends with the facility empty. The fixture sorts synthetic events to reproduce these existing feeds. Every method receives the same two immutable tuples. No event pairings, group sizes, auxiliary index or earlier result are supplied. If the source consists of unsorted reservations, constructing the logs can dominate these timings.

## Try it

Use Python 3.10 or newer and the standard library.

~~~sh
python3 -B check.py --quick
python3 -B check.py --bench --seed 17
~~~

Each input has 14,400 sessions with a nominal rate of one admission per 30 seconds. Scheduled groups contain one person, 120 people or four people. One in ten arrivals on average shifts to the next slot. Entry times vary within a slot. For a given seed the three histories share the same nominal session length of nine to eleven minutes, plus zero to thirty seconds of individual variation.

These are **isolated** median wall times in microseconds over nine shuffled rounds for seed 17. Times include each call's setup and, for generators, creation and all resumptions. The inputs already exist. No scheduling strategy is timed.

| Arrivals | Peak | Direct | Scan | Seek |
|---|---:|---:|---:|---:|
| Staggered | 24 | 291.71 | 332.42 | 536.46 |
| Hourly | 136 | 287.12 | 318.50 | 21.92 |
| Small teams | 28 | 293.96 | 333.00 | 249.46 |

Search skipped enough work on the hourly log to run about 13.1 times as fast as the direct loop. With staggered arrivals it took 84% longer. On team arrivals it saved 15% in this run, but changing to `--seed 0` reversed the ranking. The direct loop took 260.38 microseconds and seek took 330.29. Time spent choosing or running both methods can erase a gain.

## Why the answers agree

Let `S` and `E` be the sorted starts and ends. Every duration is positive, so `S[i] < E[i]` even though the logs are sorted separately.

**Direct and scan.** After processing `j` arrivals, let the peak so far be `j - r`. If the next arrival is at or after `E[r]`, at least `r + 1` sessions have finished. This arrival cannot increase the peak, so increment `r`. Otherwise at most `r` have finished and the peak rises by exactly one. This gives a linear scan with one comparison per arrival. The generator pauses every 256 arrivals, using a bounded tuple slice.

**Seek.** Let `L(i)` count starts strictly before `E[i]`. The peak is the maximum of `L(i) - i`. The first release in each tie represents the load immediately before that time. Later releases in that tie give smaller values.

With best value `b`, test position `p = i + b`. If `p` reaches the log length, no remaining release can improve the answer. If `S[p] < E[i]`, a binary search finds `L(i)` and raises the best value. Otherwise every remaining release at or before `S[p]` has at most `p` earlier starts, so skip all of them. The search can stop before index `p` because `E[p] > S[p]`.

Seek uses at most 32 probes per block, one binary search apiece, with at most 14 comparisons per search on these logs. For peak `K` among `n` sessions it visits at most `n - K + 1` release indices. An index giving the first maximum is at most `n - K`, cannot be skipped, and after it is visited the stopping rule excludes every larger index beyond that bound. Tiny jumps can still cost logarithmic work each.

Each generator yields only `None` and returns the answer on completion. Closing one discards its local progress. The checker compares against grouped timestamp changes, counts occupancy directly on 1,716 small interval multisets, and tests ties, block boundaries, cancellation by closing, and fresh restarts.

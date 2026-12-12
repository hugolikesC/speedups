# Strict ranks across two event streams

Given two already chronological logs, count all pairs in which the left event happened strictly before the right one. This summarizes relative arrival order without constructing millions of pairs. Each request contains 16,384 events in total, with irregular positive gaps and **no repeated event values**. Both logs arrive in order from their sources. Every procedure receives only the same two immutable tuples and computes its own bounds and ranks from scratch.

Run with Python 3.10 or later and the standard library.

~~~sh
python3 -B check.py --quick
python3 -B check.py --profile
~~~

The full check compares 4,900 small products with literal pair enumeration, exercises scan boundaries and ties, and checks nine full requests by counting later right events for each left event. It also checks that closing one iterator leaves another independent.

## What to expect

These are example **CPU microseconds per complete request** from the profile command. Each column is a median of seven shuffled rounds after a warmup. The input logs are supplied, and all per-call preparation and generator resumes are timed. The procedures run separately.

| Input | Plain merge | Adaptive direct | Sweep | Runs |
|---|---:|---:|---:|---:|
| Mostly alternating | 321 | 340 | 340 | 1,811 |
| Batched arrivals | 303 | 36 | 275 | 35 |
| Draining a backlog | 339 | 152 | 332 | 281 |

The sweep won among the two generators on alternating traffic. Long bursts favored runs by nearly 8×. The third trace begins in bursts and switches to interleaved traffic after three quarters of its events. Here the adaptive direct method beat **both** generators by changing algorithms partway through and retaining the completed work. On alternating traffic even that adaptation cost about 6% over a plain merge. These timings are illustrative, with no timing assumptions in the result.

## Why all answers match

For a right value `v`, its contribution is the number of left values strictly below it. These ranks never decrease. Right values at or below the first left value contribute zero. Those above the last contribute the whole left length. Two initial binary searches trim those tails. Empty inputs contribute zero.

* **Sweep** finds the next rank by binary search, then advances a left cursor while its value is smaller. A second search limits the right slice to 192 events and to values at most 256 left positions beyond the starting rank. This bounds each block to two searches, up to 192 right probes and 256 linear left advances. An initial search may jump farther across a gap.
* **Runs** finds rank `r` by lower bound in the left log. Every following right value through `left[r]` has that same rank. An upper bound in the right log skips this entire group, including ties. The next rank is at least `r + 1`. A block processes up to 24 groups with two searches each.
* **Direct** measures progress over four such groups. If the two cursors advanced fewer than 64 positions in total, it scans up to 512 right events before trying groups again. This practical heuristic changes only the work used to count the next prefix. The plain merge is a separate unchunked control.

Both generators yield only `None` at block boundaries and return an integer. Closing a generator discards its private cursors. All searches are logarithmic in the log lengths. Unsorted streams would require extra preparation, and repeated probing can cost more than merging when ranks change frequently.

# When a dispatch queue can skip the event engine

The four-policy `fit` planner ran **4.0× faster on a queued instrument, 5.0× faster on mixed reservations and 1.45× faster on a busy shared pool**. Every returned job, start time, end time and tie matched. The extra checks slowed one trace with a late conflict. If FIFO is sufficient, it can cost much less than either version of `fit`.

Run beside [dispatch.py](dispatch.py) with Python 3.10 or newer.

~~~sh
python3 -B challenge.py
~~~

~~~python
from challenge import prepare, fast_fit, schedule
from dispatch import Job, Limits

jobs = [Job("sample", 0, 1, 1), Job("flush", 1, 1000, 1)]
plan = prepare(jobs, Limits(1000, 1, 1, 1))
same_policy = fast_fit(plan)
best_span = schedule(plan)  # Exact when plan[2] is true, otherwise fast_fit
~~~

## Costs and controls

These are local CPython 3.15.3 **planner CPU milliseconds** for 1,536 generated jobs per row. Only the last column measures simulated elapsed time. Each timing is a median of five shuffled rounds after one warmup.

| Trace | Setup | FIFO | fit | fast | fit reused | fast reused | fit span in ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Instrument | 0.284 | 2.559 | 21.130 | 5.287 | 21.237 | 4.865 | 54,645 |
| Reservations | 0.762 | 2.565 | 27.433 | 5.466 | 25.930 | 4.965 | 56,149 |
| Sparse | 0.178 | 1.419 | 22.317 | 0.715 | 22.042 | 0.563 | 153,558 |
| Light pool | 0.168 | 1.249 | 20.180 | 0.701 | 19.466 | 0.558 | 11,507 |
| Shared | 0.280 | 2.496 | 22.383 | 15.437 | 22.023 | 14.857 | 7,740 |
| Late clash | 0.660 | 1.469 | 22.942 | 23.275 | 22.044 | 22.657 | 46,035 |

FIFO, fit and fast include input validation, sorting, planning and output construction. Setup measures `prepare` separately, including the exclusivity check already charged to fast. Reuse starts from validated, release-sorted rows and retains the exclusivity decision for fast. No schedule is cached. Generation and output checks are untimed.

The 29–31× gains came from traces with zero wait. The last trace had 1,536 distinct work values and a conflict between the final two jobs, defeating the shortcuts. Fast took 1.5% longer there, a difference small enough to vary across runs. FIFO saved CPU on the shared pool but raised the simulated span to 8,872 ms.

## Why the decisions match

For a job of duration $d$ and a rolling window $W$, set $g=\max(d,W)$. A trace is exclusive if every job forces every other job to start at least $g$ later whenever it goes first.

* For $d<W$, every partner must exceed a rolling quota together with this job.
* For $d>W$, every partner must exceed concurrent capacity together with it.
* At equality, either conflict suffices for each pair.

These tests are exact. A violating pair can run after all releases with a gap of $d$, $W$ or zero respectively. Otherwise the next job must wait the full gap, when both charges and occupancy have expired. Sorting by seats and sweeping a growing prefix of possible partners in each case costs $O(n\log n)$ overall. Keeping two minimum work values permits exclusion of the query itself.

On exclusive traces FIFO implements first feasible. The other priorities need only a ready heap keyed by rank and stable arrival index. The original completion and wait criteria break ties. On shared traces, groups separated by a full clearance of earlier charges and occupancy can start at release if even their combined demands fit. Whenever first feasible achieves zero waits, it attains the completion lower bound and wins every tie.

For other shared traces, the event engine can use bit sets instead of searching priority trees. Higher bits represent earlier jobs in stable priority order. A release sets its bit. Intersecting this active set with the two cumulative sets for affordable work and seats gives exactly the feasible jobs. Remove the highest bit to dispatch the earliest one. The script limits this index to 64–4,096 jobs and at most 512 distinct cutoffs across both axes. This caps the logical prefix payload near two million bits per priority, plus Python overhead. Integer operations can touch many words. Outside these limits the original index handles dispatch.

## A different objective can justify waiting

In the example, all eager policies finish at 2,000 simulated ms. Waiting one millisecond to start the flush lets the sample finish at 1,002. The optional `tail` rule minimizes makespan on exclusive traces. It can sacrifice wait-time tie breaks.

Sort by release $a_i$. Define $B_i=a_i+\sum_{k\ge i}g_k$ and $T=\max_i B_i$. Charging each job its full gap gives minimum padded finish $T$. Jobs from $i$ onward cannot clear before $B_i$. Release order attains the maximum of these lower bounds. With job $j$ last, its earliest real finish is

$$
d_j+\max\left(T-g_j,\ \max_{i>j}B_i\right).
$$

The second term uses zero for an empty suffix. Jobs released later in the order must clear before $j$ starts. Scheduling everyone else in release order attains both bounds together. Earlier suffixes lose $g_j$, later suffixes stay intact and $B_j-g_j$ is at most $B_{j+1}$ or equals $a_j$ at the end. Compute $T$ in release order, then scan backward tracking the remaining gap sum and maximum. Stop when that maximum is at least the best finish minus one. Each remaining duration is at least one millisecond. The decision takes linear time and constant extra space after sorting.

On the instrument, direct serial FIFO, an optimized prefix-array version and `tail` took 0.823, 1.088 and 0.930 ms including setup. Their spans were 54,646, 54,645 and 54,645 ms. On sparse input the two exact methods were effectively tied at 0.795 and 0.799 ms. Direct FIFO did the same work in 0.685 ms. The script checks every shorter pair gap on 180 tiny traces, compares exact schedules with 2,088 permutations across 73 exclusive traces and checks full `fit` equality, including four cases on the mask selection boundaries.

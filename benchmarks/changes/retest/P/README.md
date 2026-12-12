# When the saved dashboard falls behind

The original [adaptive evaluator E](../../E/candidate.py) can return a stale value after a user opens one tile and returns to a panel. Two tiny streams reproduce this under the [edit contract](../../PLAN.md). Four separate pairs of synthetic workloads test how much work E does when its answers are correct.

## Reproduce

Run from this directory with Python 3.10 or newer and the standard library.

~~~sh
python3 -B witness.py
python3 -B check.py
PYTHONHASHSEED=280173 python3 -B bench.py
PYTHONHASHSEED=280173 python3 -B bench.py --csv > rerun.csv
~~~

The original E source has SHA-256 `58a0b7836eec7bd7d9bbbbee81caa8d55916e4382422fab5d2aa5f0e96f93581`. For that source, [check.py](check.py) requires five specific mismatches. For another revision it requires correct answers. Use `python3 -B witness.py --require-correct` as a regression test. It exits 1 on the original.

## Wrong answers

Both [examples](witness.py) evaluate a request with one call to `read(request)`. They use ordinary strings, small integers and missing values.

* **Dashboard.** The first frame shows 24 tiles. The cold trial leaves the first three slots untracked. The first tile becomes 5 in a frame with no requests. A single-tile view reads 5 and caches it. The other 21 tiles then change. The panel shows `None` in its first slot. Invalidating 21 of 22 entries exceeds even the maximum trial threshold, so clock noise cannot prevent this failure.
* **Counters.** Five views show counters `a, b, b, b, b`. Two successive edits to `a` pause tracking. A third edit sets `a` to 3 while the panel is hidden. A single view correctly reports 3. After `b` changes to 4, the panel reports `[2, 4, 4, 4, 4]`. No clock trial runs here.

The singleton lookup fills a cache entry without updating the saved panel. When tracking pauses and another edit invalidates entries, E rebuilds the list of missing positions from the cache. The newly cached tile disappears from that list while its stale value remains in the saved panel. A repair must refresh previously untracked positions that now have cached values before trusting the new list.

The checks also reproduce this with another page in place of the empty frame, a deletion that changes the read path, and an integer zero returned instead of Boolean false. Comparing values alone misses that last failure.

## Cost on correct outputs

The following counts are evaluator calls on the original source. E and the [direct and validation controls](../../controls.py) receive the same [generated data](cases.py) and fresh frame iterators. Each of the three pairs below gives the same answers by ID. The ticket pair also checks that each method preserves the requested order.

| Stream | Direct | Validate | E |
|---|---:|---:|---:|
| p-history | 6,492 | 6 | 2,166 |
| p-archive | 6,492 | 6 | 6 |
| p-tariffs | 1,380 | 40 | 700 |
| p-neighbor | 1,380 | 40 | 40 |
| p-tickets | 640 | 268 | 640 |
| p-summaries | 640 | 268 | 268 |

**Historical corrections.** Three meters use the previous shift's 720 minute readings until live values arrive. E keeps subscriptions to the old readings. Correcting each one triggers 2,160 unnecessary calls. Correcting an older shift avoids them. In a local CPython 3.15.3 run, E took 3.256 and 3.080 ms on p-history for the two seeds. Direct took 1.188 and 1.114 ms. Validate took 1.684 and 1.605 ms.

**Tariff changeover.** Twenty sites switch from a market rate to individual contracts. A later update to the old rate evicts every cached site. E recomputes the panel for 32 ticks and once more to refill the cache. Updates to the neighboring market leave the cache intact.

**Ticket order.** Each desk displays six queue summaries and four new tickets. Highlighting the lead ticket before the summaries puts new arrivals at all four positions E samples for overlap. E bypasses the entire batch. Moving that ticket after the summaries lets E reuse all 12 summaries across the two desks.

**Opening time.** A fourth pair opens a report just before or just after import. Only the first frame's answers differ. A cheap initial trial can pause tracking for 32 subsequent frames even as expensive work starts. Its decision depends on measured time. Instrumentation can change the choice, so the checks report call counts separately and impose no fixed count here.

[bench.py](bench.py) excludes every known incorrect stream. It uses seeds 399989 and 771217, two warmups and all six method orders shuffled per stream. Medians include setup, every update, routing and output materialization. Generation and exact type, value, list ownership and input checks run outside the timer. These probes target specific behaviors and do not estimate their frequency in other applications.

## Rechecking the repair

The [repair](repaired.py) is a separate copy of the frozen E with a change
to the paused, repeated-layout branch. When an edit makes a saved row dirty,
the code now refreshes positions already available in the cache while
collecting the missing positions. A detail view can move an old gap into
the first group. Its saved value must also be updated.

Use `python3 -B check_repair.py` from this directory. It checks the five
witnesses against all entrants, the repair against the eligibility checks
and the six permutations per seed and batch in the [diagnostic timings](times.csv).
Those measurements compare direct, validation and the **original E** only
on cases where they returned correct answers. The repaired copy has no
place in the frozen experiment or its ranking.

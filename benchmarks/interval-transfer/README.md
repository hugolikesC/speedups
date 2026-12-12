# When to index time windows

[WindowPlan](windows.py) answers an unknown stream of overlap queries on a fixed snapshot. It starts with two sorted endpoint columns. Repeated work in one area can pay for a local [IntervalIndex](../../speedups/intervals.py). Wide requests can pay for lighter summaries covering the full snapshot. Both decisions use [AdaptiveQuery](../../speedups/queries.py). No answer cache or future requests are needed.

## Run

From the repository root with Python 3.10 or newer, standard library only.

~~~sh
python3 -B benchmarks/interval-transfer/check.py
python3 -B benchmarks/interval-transfer/calibrate.py
python3 -B benchmarks/interval-transfer/transfer.py
python3 -B benchmarks/interval-transfer/transfer.py --csv > rerun.csv
~~~

Use `--quick` for one measured round or `--seed 334471` for a different snapshot. The [summary](SUMMARY.md) discusses the [recorded measurements](sample.csv). In a script with this directory and the package on the import path, use the planner as follows.

~~~python
from windows import WindowPlan

plan = WindowPlan([(0, 5), (2, 8), (2, 8), (9, 10)])
report = plan.query(3, 9)
assert tuple(report) == (3, 12, 5, 3)
~~~

The fields are overlapping interval count, sum of clipped lengths, covered length and peak concurrency. Time units are integers. Intervals and queries are half-open. Empty intervals contribute nothing, duplicates count separately and reversed bounds raise an error. Use one caller at a time and a new plan after any input change.

## Why the columns work

Sort starts `S` and ends `E` separately after removing empty intervals. Pair equal ranks. Each `S[i] < E[i]` because at least `i+1` starts preceded the first `i+1` ends. These new pairs have the original endpoint multisets. At any time the number active equals starts so far minus ends so far. This determines both integrals and the peak. For a nonempty window `[a,b)` the count is starts before `b` minus ends through `a`. Identity-sensitive questions would need the original pairs.

The matching ranks form `[lo,hi)`, where `lo` counts ends through `a` and `hi` counts starts before `b`. Sum clipped ends minus clipped starts. For coverage, subtract positive gaps `S[i] - E[i-1]` from the span between the first clipped start and final clipped end.

At start rank `i`, depth equals `i+1` minus the number of ends through that start, processing tied arrivals in order. A running maximum `p` can rise by only one per start. It rises exactly when `S[i] < E[i-p]` with rank `i-p` in range. Scanning in reverse exchanges starts and ends. `Columns` scans the shorter interior side. `RankBlocks` stores endpoint sums, gaps and peak information per 32 ranks. At interior starts the global depth is exact because the excluded lower ranks have ended and higher ranks have yet to start. Whole-block maxima seed the scan of boundary fragments. The rank guard prevents negative indexing when a later block already supplied a high peak.

## What gets built

With the default size 256, a request spanning at most 256 ranks fits in two adjacent blocks aligned at `floor(lo/256)*256`. Each such region has its own setup budget. After a purchase, the last regional index can serve another window immediately if the preceding end is at or before its left edge and the next start is at or after its right edge. Missing neighbors impose no restriction. No omitted interval can intersect that window.

Each rank occurs in at most two local indexes plus one snapshot-wide structure. This bounds the indexed row count. Memory costs vary by structure. Sorting the two columns costs O(n log n) time and linear storage. The summary path uses a slice of block peaks, so its query time and temporary space can grow with the number of blocks crossed. Large integers, frequent changes of region and many coincident endpoints can alter the economics.

The quotes are fixed, approximate operation counts. Separate calibration uses irregular logs of 1,024 and 2,048 intervals. A scan charges one unit per interior endpoint plus seven per iteration of the shorter Python loop. A local index costs `128n + 512` units for its region. Whole-snapshot summaries cost `14n + 128`. For summaries, boundary starts require more work than complete blocks. See `Columns.quote` for the service prices. For each controller separately the offline optimum is the lesser of all direct quotes summed, or setup plus the sum of the cheaper quote per call. The controller spends at most twice this amount in quote units for the calls it sees. Before purchase the forgone savings stay below setup. Afterwards each call through that controller takes the cheaper route. It gives no wall-time bound for the whole plan, including shortcuts or routing overhead.

To verify the setup decisions separately from the timings, run this from the repository root. It prints the workload, method, one-based request number and number of rows added.

~~~sh
python3 -B - <<'PYTHON'
import sys
sys.path.insert(0, "benchmarks/interval-transfer")
from transfer import METHODS, SEED, sessions, workloads

rows = sessions(SEED)
for name, windows in workloads(SEED):
    for method in ("quoted", "transfer"):
        build = METHODS[method]
        plan = build(rows)
        previous = 0
        for i, window in enumerate(windows, 1):
            plan.query(*window)
            count = plan.built_rows()
            if count > previous:
                print(name, method, i, count - previous)
                previous = count
PYTHON
~~~

## Controls and measurement

The generated sessions arrive in unsorted daily batches, with weekday peaks, overnight stays and some times rounded to five minutes. Every round rebuilds each method from the same immutable input. Windows within a stream are distinct.

Narrow windows last 5 to 120 seconds and broad windows span 12 to 22 days. Detail windows last 2½ to 4½ hours around a morning peak. The burst keeps one day in view and roaming rotates through 28 days. Short visits shuffle those days, issuing two to six requests per day before moving on. This challenges a rule that treats a short run as evidence of sustained reuse. The mixed stream starts with 32 narrow windows, continues with 160 detail queries on one morning and ends with 42 broad windows.

| Method | Work paid for |
|---|---|
| filter | Scan valid input on every call and sort only matches. |
| columns | Sort both columns once and scan interior events. |
| eager | Build the original interval index immediately. |
| blocks | Build all 32-rank summaries immediately. |
| prefix | Store prefix sums and depth at every start. This control uses the package's internal `_Peaks` table. |
| quoted | One full-index controller after shared endpoint lookup. |
| global | Also bypass unprofitable tiny requests and commit to the last built index. |
| local | Offer local indexes and keep a full index for wide requests. |
| first | Use the same regions, tiny scans and broad summaries as transfer. Build each structure on first eligible use. |
| repeat | As first, with regional indexing delayed until three consecutive local candidates use the same region. |
| transfer | Use local indexes and offer rank summaries for wide requests. |

The last three methods share the same structures, so their comparison tests setup timing and routing costs. The repeat counter sees only calls reaching the local decision. Wide requests, tiny scans and hits on the most recent index bypass it. The full index and the prefix control use different data structures.

Each answer is checked outside the timer. Independent tests clip the original pairs and integrate signed endpoint changes. The CSV separates construction CPU, stream CPU including lazy builds, total CPU and elapsed wall time. `indexed_rows` counts rows processed by secondary structures, including shared ranks each time. It excludes the initial column sorts. Input generation, reference answers and teardown are outside the measurements.

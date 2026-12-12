# Let a filter choose which condition to check first

For an AND query we can stop at the first false condition. The work saved depends on which condition fails, how much it costs, and how its result depends on earlier conditions. A simple rule like putting the cheapest test first can spend time on tests that almost never reject a row.

## Plan before timing

The experiment compares automatic predicate ordering with **all six fixed orders** of three conditions. The inputs for each call are a tuple of three opaque, deterministic predicates and a list of rows. Return a list of the selected rows, in input order, preserving object identity. All predicates are total, return a Boolean, have no side effects and are safe to call in any order. Conditions with dependent errors or required side effects fall outside this contract.

An automatic entry exports `run(predicates, rows)`. It can choose blocks or test individual rows. It has no advance information about the predicates or data. It may only pass rows to predicates and copy row references into the output. No inspection of row values, predicate internals, names, or benchmark identity. Start each batch from scratch. To return a row, observe three true results. To reject it, observe at least one false result. Evaluate each predicate at most once on each position, including in the pilot. All learning costs count. A schedule can examine the remaining tests on an already rejected row to learn. No calls on synthetic rows.

### Controls and selection

* The original order is the direct control. Each fixed order binds three local functions and uses a list comprehension with short-circuiting. A stronger baseline chooses the fastest of these six medians **separately on each batch** with hindsight. Also report what happens if one fixed order must serve the entire set.
* Three independent automatic methods and a simple reference pilot compete. The reference observes all three conditions on up to 96 initial rows, orders them by measured cost per rejection and short-circuits the rest. Auditing is independent of timings. Incorrect methods cannot win selection.
* Six contributors each supply three cases. Select a method from 12 batches (C, G, N, R), then record the choice before opening six more (H, O). A separate source-code workload in a fixed earlier revision provides additional evidence. Only the original selection counts. Do not retune after opening test cases.
* The primary score is the geometric mean across cases of the fastest fixed time divided by the adaptive time. Larger is better. Select by exact product of median-time ratios, breaking ties by ascending method name. Show wins, losses, medians, worst case, summed times and the comparisons with original order separately. A sum of medians represents one weighting of the cases.
* Run two untimed warmups and two randomized rotations of the complete roster per case. Each rotation uses every starting position once, with a fresh shuffle of the base order. Use a monotonic nanosecond clock. Time one complete batch, including setup and result materialization, excluding data generation and correctness checks. Supply identical materialized rows and predicates to all methods within a case. Measuring repeated runs on those objects permits warm data and hash caches.
* Check every timed result by identity and order. Separately pass opaque position tokens through instrumented predicates to verify actual decisions and per-position call limits. Instrumentation changes observed costs. These call counts describe the audit pass only.
* Use CPython with `PYTHONHASHSEED=280173` and primary seed 431203. Repeat with seed 913439 without changing the selection. The input builders and automatic methods are developed in separate directories, using the same project, hardware and model family. These are internal tests.

The point of this comparison is to discover when independent work can be skipped even if no records repeat. A good result would still require interchangeable, safe-to-reorder tests and workloads with enough avoidable work.

## Fixed inputs and controls

The [plan](plan.json) contains all six input generator digests, the [fixed methods](controls.py), two independent correctness suites and the [source workload](source.py). The source workload operates on 70,313 nonempty lines from 369 Python and 110 Markdown files in an [earlier public tree](https://github.com/hugolikesC/speedups/commit/7dcd5d357cf0e5ba598617a386a899664e44ed0a). It selects annotated function signatures, Markdown table rows quoting execution time, and long lines with several words. Only the text tests are timed. It reads Git objects as data and requires the named revision locally.

The [position checks](contract.py) challenge each method on 134 batches. A [second audit](QA/README.md) checks 311 batches both with repeated objects and with individual positions distinguished. The independent audit includes 14 deliberately broken examples. Run the first two commands without Git. The last command checks the source snapshot.

~~~sh
python3 -B benchmarks/filter-order/check.py
python3 -B benchmarks/filter-order/QA/check.py
python3 -B benchmarks/filter-order/source.py
~~~

## Implementations and selection inputs

All ten methods passed both [eligibility screens](eligibility.json). We fixed the [implementation digests](implementations.json) before timing any joint comparison. The pilot and three other automatic methods compete on the same first twelve batches.

* [A · A short pilot for three filters](A/README.md) · [Implementation](A/order.py)
* [B · Choosing the order of three filters](B/README.md) · [Implementation](B/order.py)
* [F · Choosing an order for three Boolean tests](F/README.md) · [Implementation](F/order.py)

* [Three synthetic alert searches](C/README.md) · [Workloads](C/cases.py)
* [Filtering waveforms, service notes and printed stripes](G/README.md) · [Workloads](G/cases.py)
* [Measurement records with three filters](N/README.md) · [Workloads](N/cases.py)
* [Three text filters](R/README.md) · [Workloads](R/cases.py)

~~~sh
PYTHONHASHSEED=280173 python3 -B benchmarks/filter-order/study.py --eligibility
PYTHONHASHSEED=280173 python3 -B benchmarks/filter-order/study.py --split selection > selection-local.json
python3 -B benchmarks/filter-order/study.py --verify selection-local.json
~~~

Use `--repeat` for the second seed. All implementations and input families include separate local checks.

## Frozen decision

The [primary selection run](selection.json) chose [A](A/README.md) by the exact product rule. The geometric means against the fastest of six orders per case were 0.961103× for A and 0.960768× for B. This difference is too small to establish a reliable advantage. We [keep the choice](selected.json) for the other inputs without retuning.

## How well did the selection transfer?

The [decision](https://github.com/hugolikesC/speedups/commit/4126512f78da6542e5de04e3e5d46baef53f4710) preceded opening [reservations and transport](H/README.md) and [changes in rejection rates](O/README.md). Across the six batches A beat the original order in three on both runs. It lost to the best of the six fixed orders on each individual batch. A single fixed order for the entire set was slower in total, even when chosen with hindsight.

The [short report](SUMMARY.md) interprets the totals. The [full results](RESULTS.md) link every measurement file, including the second selection seed and the source searches. The [independent audit](review/README.md) checks the recorded selection, seeded order and feasible counts of calls. The second eligibility suite also tries empty lists. All ten methods passed, so no entry was excluded by that extra check.

~~~sh
python3 -B benchmarks/filter-order/report.py
python3 -B benchmarks/filter-order/review/check_audit.py
PYTHONHASHSEED=280173 python3 -B benchmarks/filter-order/study.py --split final > final-local.json
PYTHONHASHSEED=280173 python3 -B benchmarks/filter-order/study.py --split source --repeat > source-local.json
~~~

The report works offline without Git history. Regenerating the source input needs the named earlier commit locally. New timings can differ. Only the saved first selection run determines the locked choice.

## Does the order choice still help with the same loop?

The [matched follow-up](matched/README.md) compares all six predicate orders
twice, using a comprehension and nested filters. On the six known final cases,
A's geometric mean advantage over nested filters in the original order was
1.19–1.21× across six runs. It won three or four of the six cases in each run.
On three searches of actual source lines, this ratio ranged from 1.47× to 1.64×.
A still trailed the best nested order per case on geometric mean in every run.
See the [timings](matched/RESULTS.md) and [case table](matched/cases.csv).

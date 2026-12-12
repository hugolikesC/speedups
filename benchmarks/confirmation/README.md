# Does automatic reuse survive stronger comparisons?

**Correctness update.** [Later independent tests](verification/README.md) showed
that a list subclass can fool K into copying a wrong result or skipping an
exception. Use ordinary built-in lists or the [separate adapter](K/normalize.py)
to address this issue. The recorded trials used ordinary lists. The frozen
K implementation and measurements remain unchanged.

The [previous test](../universal/SUMMARY.md) picked E, which beat a plain map on eight of nine final batches in two runs. F did well on the additional source operations. Both can lose badly if keys or comparisons become unexpectedly expensive. A second question is whether we can match most of the gain with a faster loop and no decision at all.

This follow-up treats all 27 generated workloads from the first experiment as **development data**, including its former holdouts. The earlier source operations are also familiar. All new policies can use those results. We test on new batches only after freezing one choice. These tests are internal. They share the project, host and model family.

## Rules fixed before measuring

* Keep the [pure batch contract](../universal/README.md) and [independent correctness checks](../universal/S/README.md). A [fixed control](R/README.md) can use the same efficient Python operations as a selector. Compare direct map, direct comprehension, grouping, caching, one-pass memoization, block lookup and compact grouping. Time one complete invocation with new items. Exclude input creation and validation. Never promote a wrong result based on its speed.
* Evaluate the earlier E and F along with five development methods C, K, L, M and T. Also measure the package mapper as a reference. An additional correctness audit will be recorded. Report contract violations and exclude failing entries from selection. Preserve submitted versions. Fixes after opening the new data require a separate evaluation.
* On CPython 3.15 select the eligible candidate with the highest geometric mean across 54 development measurements, 27 cases on each of two seeds. Divide the fastest of the seven fixed medians for each case by the candidate median. Compare products exactly and break exact ties by name. Freeze a single choice before opening the new cases. The original E and F are eligible. The package reference is separate.
* Four contributors G, H, N, O supply four new batches each. They work separately from the entrants. Do not change the decision in response to new cases. Compare the selected method with all seven controls, the package and all eligible competitors. Additional source tests do not affect selection.
* Use seeds 149297 and 864517, Python hash seed 280173, and two full warmup rounds per case. A balanced order gives every method each position twice and balances immediate neighbors within rounds. Save every result and actual call count. Check outputs and call counts outside the timer.
* The primary confirmation score uses the geometric mean against the best fixed method per case over both seeds on CPython 3.15. Report results separately for Python 3.10 and 3.13. A workload drawing on installed source text can differ by interpreter. Compare methods only within a run.
* Also report the direct loop ratios, strict wins above 10%, worst slowdown, best single fixed method across the set, total of case medians, and every case. Count a gain over the best direct loop only when the policy beats both direct mapping and comprehension. Tiny differences can be noise. Two data seeds from the same family are related observations.

The [fixed implementation notes](R/SUMMARY.md) explain why comparing with an efficient direct loop and a fast nonadaptive cache helps distinguish decision costs from execution costs.

## A control failed the additional call audit

The [second correctness suite](Q/README.md) found two one-item failures in the original fixed cache. A callback can have an attribute called `cache_info`. A cache wrapping that callback can inherit the attribute. The benchmark can then report zero evaluations after one call or raise an error while reading the count. Both witnesses passed the earlier checks because the older fixtures did not exercise this conflict.

The earlier study remains reproducible with its original sources. There is no indication that its timed functions used the conflicting attributes. Before timing or opening the new data we replaced the fixed cache for this study with [a corrected implementation](cached.py). A fresh partial forwards calls without inheriting the callback's attributes. All setup and forwarding costs count. The [regression test](check_cached.py) also checks that an unrelated cache cannot be cleared. This affects a benchmark control. The packaged adaptive mapper passed both audits.

~~~sh
python3 -B benchmarks/confirmation/Q/check.py
python3 -B benchmarks/confirmation/check_cached.py
python3 -B benchmarks/confirmation/validation/check.py
~~~

The [independent analysis](validation/README.md) checks timings, counts, position and predecessor balance, ranking and aggregate statistics. The measurement runner separately binds the random seeds, input generators, implementations and operating environment to each run.

## Implementations before joint timing

All seven candidates, the package and all seven fixed controls passed both independent call audits on [3.15](eligibility.json), [3.13](eligibility-313.json) and [3.10](eligibility-310.json). The roster uses the primary 3.15 screen. The [source manifest](sources.json) combines the actual implementation digests, the 27 development workloads, a familiar source workload and the four previously sealed [generator digests](inputs.json).

* The original candidates are [E](../universal/E/README.md) and [F](../universal/F/README.md).
* Five new entries are [C](C/README.md), [K](K/README.md), [L](L/README.md), [M](M/README.md) and [T](T/README.md).
* Controls include [the original loops](../universal/baselines.py), the [corrected cache](cached.py) and [three further implementations](R/README.md). The [package mapper](../../speedups/adaptive.py) is a separate reference.

The [runner](measure.py) constructs fresh input lists outside every timed call. A separate instrumented pass checks the identity and order of actual evaluations on each case. Timed calls return their evaluation count. The runner checks answer values and types and verifies admissible counts outside the timer. Timing-dependent decisions can differ in the instrumented run. A [balanced schedule](../balance.py) gives each method each position twice and every ordered pair of distinct methods two adjacencies within rounds.

~~~sh
PYTHONHASHSEED=280173 python3 -B benchmarks/confirmation/measure.py --eligibility
PYTHONHASHSEED=280173 python3 -B benchmarks/confirmation/measure.py --stage development > dev-one.json
PYTHONHASHSEED=280173 python3 -B benchmarks/confirmation/measure.py --stage development --repeat > dev-two.json
python3 -B benchmarks/confirmation/measure.py --verify dev-one.json
python3 -B benchmarks/confirmation/validation/audit.py dev-one.json dev-two.json > comparison.json
~~~

The selection uses the two saved development runs. Local measurements may rank methods differently. A previously published training result from a single contributor can use different controls and hardware conditions.

## Frozen decision

The [first development run](development-149297.json) and [second development run](development-864517.json) select **K** by exact product over 54 observations. The [locked choice](selected.json) records both input hashes and the ranking. The independent auditor and the timing runner agree. The four new generators are still sealed at the time of this decision. No method will be replaced in response to the new data.

| Candidate | Geometric mean vs best fixed per batch | Total ms |
|---|---:|---:|
| K | 0.975133 | 21.216 |
| L | 0.968783 | 21.260 |
| C | 0.967078 | 21.275 |
| E | 0.948243 | 21.444 |
| M | 0.940799 | 22.366 |
| F | 0.931533 | 22.123 |
| T | 0.917093 | 22.632 |

The comparator is the minimum median over seven fixed methods for each batch. A ratio above one favors the candidate. Totals weight expensive batches more heavily and play no part in selection.

## Opening the sixteen batches

The [published decision](https://github.com/hugolikesC/speedups/commit/1feed3b0b195bc7a7859b834435f608205b9fa2b) fixes K. After that commit we opened the four generators and verified their stored digests. Each family has four batches and separate reference checks. Any local measurements in these descriptions are illustrative and do not count toward selection or confirmation.

* [Structured imports and label normalization](G/README.md)
* [Numerical operations](H/README.md)
* [Offline media](N/README.md)
* [File synchronization and document processing](O/README.md)

Use `--stage confirmation` for these workloads or `--stage source` for the [earlier source queries](../universal/real_cases.py). The latter require Git and the stated older revision in the local object database. Both stages verify the stored selection before measuring.

## Primary result on CPython 3.15

Across [seed 149297](confirmation-315-149297.json) and [seed 864517](confirmation-315-864517.json), K scored **0.9223** against the best fixed control per case. In each run it beat both direct loops by more than 10% on eight batches out of sixteen. It beat the fastest of seven fixed methods on zero. The two seeds cover related instances of the same sixteen workloads.

Over 32 observations, summing one median per case gives 30.006 ms for the faster direct loop per case, 27.492 ms for the best single fixed policy throughout (bulk), 18.297 ms for K and 17.426 ms when a different fixed policy can be chosen for each case with hindsight. K provided 1.64× the direct throughput on this mix and 1.50× the best single fixed policy. Its worst elapsed time was 1.42 times the faster direct loop. Three automatic methods were close in geometric score. Timing noise can change their ordering.

## Repeat across interpreters

The [plain-language summary](SUMMARY.md) and [full tables](RESULTS.md) include
the two additional Python versions, developer data and four previously known
source tasks. K's ratios of direct to selected totals on the new batches ranged
from 1.51 to 1.65. All 96 observations favored the best fixed method chosen
separately after each case. That choice can vary per workload and runtime.
On the source tasks the same policy beat both direct loops on two tasks and
lost on two in each run. The six runs reuse related data on a single host.

~~~sh
python3 -B benchmarks/confirmation/report.py
python3 -B benchmarks/confirmation/Q/check.py
~~~

These commands read the repository files offline. The [report](report.py)
checks the input hashes, method list, locked decision, seeds, timing schedule
and agreement with the [independent auditor](validation/README.md). Raw files
are linked next to each table.

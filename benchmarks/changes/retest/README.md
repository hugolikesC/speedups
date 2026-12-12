# Retest of incremental methods

The [preregistered decision](https://github.com/hugolikesC/speedups/commit/edcfa90d4136413e49f1d3a429e13f943f4e3379)
chose E and specified no substitute after a correctness failure.
Before the new inputs were opened, a team testing the method on a tiny
dashboard [found a stale value](../README.md#later-failure-of-e).
The [reproduction](../check_dashboard.py) returned the same wrong value on
all three Python versions. **The primary method failed. There is no replacement
primary score.** The remaining methods are secondary comparisons.

The [six generator hashes](inputs.json) record the twelve new application
streams before running them. A supplementary pair from source history
has a separate digest in the method freeze. For the [original contract](../PLAN.md)
the initial mapping stays stable for the lifetime of each run. Every
visible change is supplied through an edit. A caller reusing the same
container for successive frames can replace its contents after a yield.

A new [validation control](V/README.md) checks whether the values previously
read for a request are a subset of the current snapshot. A field read while
absent is recorded explicitly. A failed validation replaces the old read
set even when the output stays equal. The measurement includes the cost of
tracking that history.

## Methods and checks

The coordinator kept all new inputs sealed through the method freeze. The [workload
digests](workloads.json) include the supplementary source generator.
The [source manifest](sources.json) fixes the implementations, timing code,
checkers and eligibility results in the same commit. The original methods
are pinned to the [previous study](../sources.json).

* [W](W/README.md) indexes fields to find requests affected by an edit.
* [X](X/README.md) replays an ordered row and repairs changed positions.
* [Y](Y/README.md) chooses a reuse strategy without keeping a saved panel.
* [Z](Z/README.md) targets mixtures of recurring and one-off requests.

The [new independent tests](Q/README.md) and [two further regressions](audit/README.md)
join the original audits and [dashboard test](../check_dashboard.py).
Only E failed on [3.15](eligibility.json), [3.10](eligibility-310.json) and
[3.13](eligibility-313.json). The runner restricts all measurements to methods passing every screen on
all three interpreters. It records the number of evaluations on separate
instrumented runs. A timing decision may change during instrumentation.
The [offline cache bound](H/README.md) asks how many calls could be skipped
with a given capacity if the whole request history were known. It uses
future information and does not enter the online timing comparison.

~~~sh
PYTHONHASHSEED=280173 python3 -B benchmarks/changes/retest/benchmark.py --eligibility
python3 -B benchmarks/changes/retest/Q/check.py
python3 -B benchmarks/changes/retest/audit/check.py
python3 -B benchmarks/changes/retest/H/check.py
~~~

## After opening

[The final freeze](https://github.com/hugolikesC/speedups/commit/0ec402589c9fc5e316410b058933d7420063bd2d)
locked all twelve eligible methods and the screens before the new tests.
The streams cover [configuration and builds](C/README.md), [order
costs](D/README.md), [meters and conveyors](K/README.md), [masks and
icons](L/README.md), [guide and display edits](M/README.md) and [room and
appointment requests](R/README.md). The [two additional views](N/README.md)
use twelve editions of this public repository. The [diagnostic cases](P/README.md)
and the later repair have no part in the timing roster.

[Full comparison](RESULTS.md) · [Short report](SUMMARY.md)

The fixed V method had the lowest total and the highest geometric score
on each interpreter across the twelve streams. On Python 3.15 it took
36.70 ms against 46.56 ms for direct evaluation and 36.85 ms for B.
It beat direct on half the observations. Picking a fixed method per stream
and seed with hindsight lowered the time to 29.22 ms. All figures are
secondary comparisons. Several competing times are close.

A [follow-up on cache capacity](budget/README.md) compares evaluator calls at 16 through 256 entries to offline bounds. It covers the initial and retest streams. It measures how much work eviction can cause even with the same edit log.

The [current-list policy](lookahead/README.md) can prevent eviction of an
answer just before its next use. Its [measured cost](clocks/RESULTS.md)
depends on the workload. See the [short window](window/README.md),
[one-step decisions by cost](window/PAIRS.md) and [exact weighted solver](weighted/README.md)
for results with limited lookahead or expensive evaluations.

~~~sh
python3 -B benchmarks/changes/retest/report.py --check
python3 -B benchmarks/changes/retest/report.py
PYTHONHASHSEED=280173 python3 -B benchmarks/changes/retest/benchmark.py --stage streams > first.json
PYTHONHASHSEED=280173 python3 -B benchmarks/changes/retest/benchmark.py --stage streams --repeat > second.json
python3 -B benchmarks/changes/retest/benchmark.py --verify first.json
~~~

Replace `streams` with `source` for the Git pair. Regenerating those inputs
requires local Git history. Rebuilding the reports and checking stored
records needs no Git history or network access.

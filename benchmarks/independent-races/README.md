# When a step is a poor measure of work

**[Results for all 27 requests](RESULTS.md) · [Short report](SUMMARY.md)**

The equal-weight time scheduler beat direct execution on eight requests in both runs. It lost all 27 comparisons with the best individual method in each run. The best individual method is chosen separately for each request in hindsight.

A single merge operation and one binary search have different costs. Even two steps of the same algorithm can take different amounts of time. The [step scheduler](../race/README.md) gives each method a fixed number of advances. A second policy, [timed_race](../../speedups/race.py), adjusts future turns using the measured duration of earlier turns on that same request.

This is a cooperative form of [proportional-share scheduling](https://dspace.mit.edu/entities/publication/8c904d2a-0875-4130-8cc1-a56c4bbf1b75). It uses one thread. Every candidate needs a fresh Python generator with bounded work between yields. Factories must return equivalent results and permit safe early close. Both schedulers attempt to close all generators in reverse order. A failure during cleanup can replace a result.

~~~python
from speedups import timed_race

def contains(items, target):
    for item in items:
        if item == target:
            return True
        yield
    return False

values = (6, 2, 4, 7, 9)
result = timed_race({
    "front": lambda: contains(values, 9),
    "back": lambda: contains(reversed(values), 9),
})
assert result.value is True
print(result.winner, result.counts, result.charged_ns)
~~~

The example shows the interface. Use ordinary membership for a tuple of five values.

## Accounting guarantee

Each turn advances up to `quantum` steps. On the first turn this also includes creating the generator. The scheduler charges the interval measured by a monotonic clock, with a minimum of one nanosecond. It selects the method with the lowest total charge divided by weight and breaks ties in insertion order.

Let *Cᵢ* be a method's cumulative charge, *wᵢ* its positive integer weight, and *Mᵢ* its largest charged turn, all on the same run. Pick any reference method *j*. Immediately before a different method *i* last ran, its charge per unit weight was at most that of *j*. Method *j*'s charge can only increase. Adding *i*'s last turn gives

```text
Cᵢ ≤ wᵢ Cⱼ / wⱼ + Mᵢ
```

The same inequality holds for unstarted methods, whose charges and maximum turns are zero. Summing all terms yields

```text
sum(Cᵢ) ≤ sum(wᵢ) Cⱼ / wⱼ + sum(Mᵢ for i ≠ j)
```

With two methods weighted 9 to 1, the combined charge is at most 10/9 of the first method's observed charge plus the other method's largest turn. This is an accounting bound within the observed schedule. It does **not** compare to the time the first method would have taken alone. It excludes choosing turns, bookkeeping between turns, packaging the result and closing suspended generators. An expensive turn can dominate the entire run, and there is no forced preemption.

## Independent checks

The [independent verification](../race/check_timed.py) calculates priorities with exact fractions and supplies a controlled clock. On CPython 3.10, 3.13 and 3.15 it checked 33,868 inequalities per run, including changing costs, equal timestamps, very large weights and interrupted races.

~~~sh
python3 -B benchmarks/race/check_timed.py
~~~

## Comparison plan

The [frozen plan](plan.json) records the implementation digest, the measurement script digest and two data and order seeds. Each of nine independent contributors supplies three requests for one task, using different inputs. Three nonadaptive comparisons are the ordinary direct implementation and each resumable candidate alone. Time both schedulers with equal weights and with 9 to 1 weighting for the first candidate. All runs use one step per unit and each query starts fresh.

The primary comparison divides each direct implementation's median time by the median for the equal-weight time-based scheduler. Report every case, the median and geometric mean of case ratios, wins and losses, and comparisons with both isolated generators. Repeat on the second seed without changing policy. The source cases are developed independently of this scheduler. This is a same-project test on generated data.

Every case receives two warmups and 14 timed rounds. Randomized rotations place each method twice at every position. Measurements include the entire query, factory and cleanup work. Supplied inputs and any common preexisting data structures are built before the timer. Check answers, step totals and both time-charge inequalities outside the interval. The raw data retain all trials.

## Protocol amendment before the independent cases

Review of the [development runner](https://github.com/hugolikesC/speedups/blob/67fc63cda43984ed26d56ceb21b991f820249e41/benchmarks/independent-races/compare.py) found a small asymmetry. Each isolated generator checked for an empty yield during every timed step. The two schedulers did that check only indirectly, through verification of completed answers. We moved this validation into a single untimed pass over each generator before executing the independent workloads. The updated runner also checks its own digest. Both digests are retained in the plan. The primary comparison of the direct control with the time-based scheduler is unchanged. The table below preserves the original development measurements. A [repeat on these eight cases](known-recheck.json) uses the corrected timing procedure.

Read the [independent audit](AUDIT.md) for exact winner checks, cross-method time accounting and paired uncertainty calculations. In the original eight cases, the geometric mean ratio of direct to equal-weight timed execution was 1.13×, yet direct won six comparisons and spent less time in the sum of case medians. A small number of wins can dominate a summary statistic.

## Independent workloads

The [source hashes](sources.json) fix nine families of three requests each. Each family includes a direct method, two resumable methods and separate correctness checks.

* [Counting documents containing two terms](I/README.md) · [Checks](I/check.py)
* [Exact nonsingularity of one integer matrix](J/README.md) · [Checks](J/check.py)
* [Total observed trip time](K/README.md) · [Checks](K/check.py)
* [Overlap of two document masks](L/README.md) · [Checks](L/check.py)
* [Peak demand from chronological logs](M/README.md) · [Checks](M/check.py)
* [Two banks for a pipeline](N/README.md) · [Checks](N/check.py)
* [Exact routes on occupancy maps](O/README.md) · [Checks](O/check.py)
* [Strict ranks across two event streams](P/README.md) · [Checks](P/check.py)
* [How many receipts do two logs share?](Q/README.md) · [Checks](Q/check.py)

Run these commands from the repository root with Python 3.10 or newer. The audit reads the raw data without repeating the timings.

~~~sh
python3 -B benchmarks/independent-races/compare.py > first.json
python3 -B benchmarks/independent-races/compare.py --repeat > second.json
python3 -B benchmarks/independent-races/audit.py first.json
python3 -B benchmarks/independent-races/report.py first.json second.json
~~~

## Earlier cases used for development

Use `--known` to reproduce the eight original examples. The new policy found the late log marker in 79 µs against 978 µs for direct containment. It lost on an absent marker and on the balanced routing request. The complete [measurements](known.json) include direct and isolated controls.

Case | Plain µs | First | Second | Equal | 9 to 1 | Time | Time 9 to 1
---|---:|---:|---:|---:|---:|---:|---:
route-distribute | 43.98 | 3,173.94 | 26.35 | 84.77 | 480.38 | 71.40 | 282.69
route-collect | 57.31 | 25.40 | 3,016.21 | 72.83 | 30.62 | 66.02 | 46.92
route-balanced | 466.40 | 344.98 | 342.13 | 794.92 | 421.35 | 770.69 | 425.29
ids-snapshots | 3,562.62 | 3,434.92 | 11,092.44 | 4,878.17 | 3,616.31 | 7,241.23 | 3,998.46
ids-manifest | 988.29 | 2,450.65 | 56.73 | 163.77 | 910.17 | 140.94 | 601.02
log-early | 35.31 | 33.69 | 1,055.81 | 75.08 | 39.19 | 85.52 | 51.56
log-late | 978.06 | 1,044.25 | 33.56 | 83.38 | 417.92 | 79.23 | 367.75
log-none | 1,015.25 | 1,078.08 | 1,089.04 | 2,204.69 | 1,209.23 | 2,243.50 | 1,275.83

~~~sh
python3 -B benchmarks/independent-races/compare.py --known
python3 -B benchmarks/independent-races/compare.py --report benchmarks/independent-races/known.json
~~~

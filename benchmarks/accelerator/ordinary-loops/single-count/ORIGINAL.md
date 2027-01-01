# Initial trial before the disabled-marker correction

**We rejected this candidate for release.** These timings describe the original implementation. An integration test that disabled the runtime loop marker after initialisation exposed a `TypeError`. See the [correction](corrected/PLAN.md) and [complete repeat](RESULTS.md) for the subsequent decision.

**Across 384 small cases, a new engine with the single-count check took 72–91 µs per first answer with imports ready. The 0.43 engine took 107–130 µs. Direct Python took about one.** The change makes opting into the general engine less expensive on a mix of short and long jobs.

[Before timing](PLAN.md) · [Short account](SUMMARY.md) · [Tables and worst cases](TABLES.md) · [Launch subset](SUBSET.md) · [Raw observations](measurements)

## Why this check is different

The earlier [endpoint and span check](../small-spans/RESULTS.md) could identify eight visits between two distant addresses. Its wider test saved only one or two reads per 192 calls. Most of the remaining cost came from [one count in a range](../small-spans/MISSES.md). This time keep the old quick decision first. Only look for an explicit count if the old test would proceed to source analysis.

```python
def tariff(price, n):
    total = 0
    for i in range(n):
        total += price * i
    return total


assert tariff(10**10, 8) == 280_000_000_000
```

The price is a large integer. It can defeat a test based on the spread of every input and constant in the function. The count still says eight visits. The [trial](count.py) learns three short instruction sequences from the running interpreter. Each initialises an accumulator. Two also copy one argument into local state. The prefixes end at the first loop instruction. The check compares the names, call shape, number of loops and the instructions that load the bound. It rejects a setup that writes over a parameter.

When the recognised bound is a plain integer no larger than 384 the wrapper calls the supplied function. For a negative count the range is empty. An unrecognised case takes the same route as in 0.43. Only the full planner can authorise arithmetic. This uses ordinary CPython instruction bytes and never rewrites them. The interpreter-specific check turns itself off if its probes fail.

## Measurements

The [plan](https://github.com/hugolikesC/speedups/commit/e9405670a3c594c695e7405cbd86a2b27788aab9) and [recorder](https://github.com/hugolikesC/speedups/commit/b7da7148791261dc4b6c755a360e183db6c2fb21) were published before the timings. We ran two argument seeds on CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. Each interval runs from the lowest to the highest result across four passes. Times are the means of the per-program medians. Ratios divide the release total by the trial total per pass. Values above one favour the trial.

| Group | Size | Direct | 0.43 | Trial | 0.43 / trial | Plans saved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 8 | 0.76–0.83 µs | 60.12–68.59 µs | 30.21–36.16 µs | 1.8132–2.1501× | 22–25 |
| Development | 4,096 | 368.86–440.69 µs | 274.56–289.59 µs | 275.05–290.16 µs | 0.9915–0.9982× | 0 |
| Additional | 8 | 1.08–1.28 µs | 170.25–202.89 µs | 106.98–129.57 µs | 1.5381–1.6143× | 26–27 |
| Additional | 4,096 | 919.67–1242.47 µs | 341.25–368.05 µs | 342.55–370.69 µs | 0.9929–0.9974× | 0 |
| Other shapes | 8 | 0.92–1.14 µs | 125.95–173.52 µs | 126.20–174.36 µs | 0.9952–1.0217× | 0 |
| Other shapes | 4,096 | 322.83–358.84 µs | 253.84–277.76 µs | 254.80–279.64 µs | 0.9927–0.9985× | 0 |
| All | 8 | 0.93–1.00 µs | 106.88–130.23 µs | 72.20–91.26 µs | 1.4010–1.5290× | 48–52 |
| All | 4,096 | 538.79–672.20 µs | 291.51–310.04 µs | 292.34–311.04 µs | 0.9932–0.9972× | 0 |
| Empty bytecode | 8 | 95.80–100.82 ms | 108.05–113.00 ms | 102.98–108.57 ms | 1.0348–1.0492× | 21–23 |
| Empty bytecode | 4,096 | 96.42–101.94 ms | 109.61–117.47 ms | 110.29–117.52 ms | 0.9808–1.0055× | 0 |
| Prepared bytecode | 8 | 41.10–42.25 ms | 44.55–45.95 ms | 43.55–44.89 ms | 1.0206–1.0363× | 21–23 |
| Prepared bytecode | 4,096 | 41.39–42.80 ms | 45.10–47.33 ms | 45.39–46.85 ms | 0.9917–1.0102× | 0 |

Development repeats the 192 programs from the wider test. Additional includes five other collections of 24 each. Other shapes includes 24 ranges with computed stops and the same 24 endpoint programs near zero and far away. The 384 cases are weighted by their actual elapsed times. The public research examples were selected for earlier experiments.

### The initial performance decision

The initial check passed both numerical conditions for considering a default. It subsequently failed a compatibility check. On size-eight inputs it beat 0.43 by more than a factor of 1.10 on every development and additional pass. No panel incurred more than 10% extra time on any pass. The same result does not hold for every program. The [per-group breakdown](TABLES.md#each-in-memory-group) includes groups that saved no source analyses at all.

- **All 384 small cases.** The mean fell by 34.68–39.37 µs per answer, or roughly 29–35% of elapsed time. The trial won 132–190 individual comparisons per pass, fewer than half. A minority of steep savings determined the total.
- **The 48–52 newly intercepted cases.** Their old mean was 268–307 µs. The trial averaged 4.83–5.29 µs. This [descriptive split](TABLES.md#calls-where-the-extra-test-changed-the-path) was added after seeing the results. Among the other small calls the ratio stayed within about 1% of one.
- **All 384 larger cases.** The trial kept the same 308 or 309 arithmetic shortcuts per pass. It added 0.83–2.12 µs per job on average. The direct/engine ratio of 1.74–2.24 includes the work already saved by 0.43.
- **The 31 selected launches.** These are all the single-count misses from the first Python 3.13 input of the previous study. They deliberately concentrate the opportunity. With fresh arguments, 21–23 received the new early return at size eight. Mean time fell by 3.64–5.07 ms with an empty bytecode directory and 0.90–1.58 ms with one prepared. Neither comparison reached the 1.10 gain threshold. Direct Python remained quicker from launch at both sizes.

These are costs of different first answers. For a caller that knows the count is small, invoking the original function is still the quickest choice here. For mixed inputs, the new test can reduce the cost of discovering that the planner has nothing to do. The effect depends on what fraction of calls has this particular shape.

## What was checked

The [comparison](cohort.py) constructs two private source trees. They share all module bytes except for the insertion of the extra decision and its helper in `loops.py`. The recorded SHA-256 inventory covers the baseline, the change and the scripts that construct the cases. The [recorder](timing.py) stores the method, path, answer, input and source identifiers with each observation. It checks each result, including standard output and exit status for child processes. Replaying on both recording versions also checks each version's recorded early decisions.

The [compatibility checks](check_count.py) compare the argument-aware decision with the full planner and verify the existing 4,732 examples, including ordinary exceptions and the final arguments. All 418 earlier giant witnesses retain their arithmetic path. The new cases include signed counts, both sides of 384, parameters assigned before a loop, keyword arguments, omitted defaults, effects and exceptions. A long default is tested only after checking that the corresponding decision is arithmetic.

## Reproduction

Use a complete source tree from this study. From the repository root, regenerate the tables in memory and compare them with both the original and corrected files.

```sh
study=benchmarks/accelerator/ordinary-loops/single-count
python3.13 -IBS -bb "$study/audit.py" verify
python3.15 -IBS -bb "$study/audit.py" verify
```

For fresh observations use the [pre-measurement checkout](https://github.com/hugolikesC/speedups/tree/b7da7148791261dc4b6c755a360e183db6c2fb21) and a new destination. Record one invocation at a time and retain both passes. Clocks on another machine need a separate comparison.

```sh
out=$(mktemp -d)
for py in python3.13 python3.15; do
    for turn in 1 2; do
        "$py" -IBS -bb "$study/timing.py" --turn "$turn" --dest "$out"
    done
done
```

There are 82,944 first calls in loaded interpreters and 4,464 timed launches. The latter use either an empty bytecode directory or one populated with other inputs. The process times include starting the interpreter, importing, decoding the arguments, answering, writing the output and exiting. They exclude generating inputs, preparing bytecode, installing software and checking the output. Operating-system file pages can already be warm. Timed children do not write bytecode.

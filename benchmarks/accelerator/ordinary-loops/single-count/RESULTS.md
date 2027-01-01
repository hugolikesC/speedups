# Let the loop count decide

**On 384 small cases the 0.43 wrapper took 1.40–1.49× as long as the corrected trial with modules available.** The new check cut the cost of deciding to run a short loop. Calling the original directly still took about one microsecond.

[Before timing](PLAN.md) · [Short account](SUMMARY.md) · [Tables and worst cases](corrected/TABLES.md) · [Launch subset](corrected/SUBSET.md) · [Raw observations](corrected/measurements)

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

The price is a large integer. It can defeat a test based on the spread of every input and constant in the function. The count still says eight visits. The [trial](corrected/count.py) learns three short instruction sequences from the running interpreter. Each initialises an accumulator. Two also copy one argument into local state. The prefixes end at the first loop instruction. The check compares the names, call shape, number of loops and the instructions that load the bound. It rejects a setup that writes over a parameter.

When the recognised bound is a plain integer no larger than 384 the wrapper calls the supplied function. For a negative count the range is empty. An unrecognised case takes the same route as in 0.43. Only the full planner can authorise arithmetic. This uses ordinary CPython instruction bytes and never rewrites them. The interpreter-specific check turns itself off if its probes fail.

## Why there are two sets of results

The [first trial](ORIGINAL.md) passed its timing targets. A separate package test disabled the interpreter marker after the helper built its templates. The first helper attempted to count a missing marker and raised `TypeError`. That version is recorded for review and was rejected for release.

The [corrected helper](corrected/count.py) declines immediately when the marker is unavailable. We [published the change](https://github.com/hugolikesC/speedups/commit/781adbf2036c9769e7521b0647f11b1aa3e113cc) and repeated the complete comparison with the same inputs and order. The repeat checked the correction on the same sample. All figures below use the corrected version.

## Measurements

The [plan](https://github.com/hugolikesC/speedups/commit/e9405670a3c594c695e7405cbd86a2b27788aab9) and [recorder](https://github.com/hugolikesC/speedups/commit/b7da7148791261dc4b6c755a360e183db6c2fb21) were published before the timings. We ran two argument seeds on CPython 3.13.18 and 3.15.3 on one Apple Silicon Mac. Each interval runs from the lowest to the highest result across four passes. Times are the means of the per-program medians. Ratios divide the release total by the trial total per pass. Values above one favour the trial.

| Group | Size | Direct | 0.43 | Trial | 0.43 / trial | Plans saved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 8 | 0.76–0.80 µs | 60.05–66.04 µs | 29.45–36.06 µs | 1.8239–2.0414× | 22–25 |
| Development | 4,096 | 367.38–428.72 µs | 271.48–283.79 µs | 272.24–285.16 µs | 0.9952–0.9981× | 0 |
| Additional | 8 | 1.05–1.24 µs | 170.29–194.09 µs | 106.90–125.67 µs | 1.5445–1.5970× | 26–27 |
| Additional | 4,096 | 912.01–1229.18 µs | 341.59–361.13 µs | 343.27–361.50 µs | 0.9929–0.9992× | 0 |
| Other shapes | 8 | 0.93–1.18 µs | 122.30–180.63 µs | 123.60–180.55 µs | 0.9856–1.0007× | 0 |
| Other shapes | 4,096 | 316.05–355.82 µs | 250.18–274.53 µs | 250.73–275.21 µs | 0.9929–0.9978× | 0 |
| All | 8 | 0.92–0.96 µs | 106.23–127.41 µs | 71.63–91.16 µs | 1.3977–1.4898× | 48–52 |
| All | 4,096 | 535.44–658.01 µs | 290.26–305.77 µs | 291.51–307.15 µs | 0.9955–0.9982× | 0 |
| Empty bytecode | 8 | 95.36–100.63 ms | 105.99–113.28 ms | 103.10–111.33 ms | 1.0173–1.0369× | 21–23 |
| Empty bytecode | 4,096 | 96.02–101.08 ms | 109.75–117.39 ms | 110.67–117.64 ms | 0.9916–0.9978× | 0 |
| Prepared bytecode | 8 | 41.31–42.71 ms | 44.44–46.04 ms | 42.94–45.16 ms | 1.0196–1.0425× | 21–23 |
| Prepared bytecode | 4,096 | 42.79–43.19 ms | 45.99–46.77 ms | 46.29–46.92 ms | 0.9816–1.0103× | 0 |

The 192 development programs repeat the eight groups that motivated the change. The 120 additional programs come from five earlier sets outside that selection. Other shapes covers 24 programs with relative stops and 24 with explicit endpoints, each of the latter tested near zero and far away. That makes 384 cases. These are public research examples selected for earlier experiments.

## What changed

The [two requirements](PLAN.md#how-to-decide) for considering a default both passed on the corrected trial. A gain needed a control/trial ratio above 1.10 on **all four** passes at size eight on both the development group and the additional group. Each panel also had to stay within the 10% limit on extra elapsed time. These are panel decisions. The [group table](corrected/TABLES.md#each-in-memory-group) shows the variation within them.

- **Small mix.** In the development group the release took 1.82–2.04× the trial time. The additional group gave 1.54–1.60×. Across all 384 cases the mean saving was 34.29–37.01 µs per first answer. The trial won 132–189 individual comparisons per pass. A minority of steep savings determined the total.
- **Jobs that changed paths.** The new decision intercepted 48–52 calls that would have reached analysis. On this subset alone the old mean was 266.44–297.05 µs and the new one 4.82–4.94 µs. The [split](corrected/TABLES.md#calls-where-the-extra-test-changed-the-path) describes the sample after the fact. The whole mix is the useful comparison for an unknown next call.
- **Larger mix.** At size 4,096 both engines selected 308–309 arithmetic shortcuts per pass. The trial added 0.53–1.38 µs per answer on average. The gains over direct loops at this size already existed in 0.43.
- **Fresh processes.** We kept all [31 programs](corrected/SUBSET.md) that motivated the experiment. At size eight the mean saving was 1.93–4.03 ms with empty bytecode and 0.89–1.86 ms with prepared bytecode. Neither reached a factor above 1.10 on every pass. Direct Python still finished sooner on these launch groups at both sizes.

When the caller knows the job is small, call the original. The wrapper can be useful when the same function receives short and long requests and enough of the long ones qualify for arithmetic. A declined shortcut runs the original function to completion. Check the selected method before trying an input too large to run directly.

## How often is the larger input worth it?

The [request mix comparison](corrected/MIX.md) reweights the two measured sizes. With imports ready, the first whole percentage of large requests at which the wrapper beat direct Python on all four passes fell from 36% to 29% across the 384 cases. Removing one group at a time moved the 0.44 result between 26% and 32%. The [interactive chart](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.3.0/First-answer-mix.html) uses only the corrected observations. Save the file and open it locally. It also compares the same 31 programs with and without interpreter startup.

## Replaying the evidence

The [comparison](cohort.py) constructs two private source trees. They share all module bytes except for the insertion of the extra decision and its helper in `loops.py`. The recorded SHA-256 inventory covers the baseline, the change and the scripts that construct the cases. The [recorder](timing.py) stores the method, path, answer, input and source identifiers with each observation. It checks each result, including standard output and exit status for child processes. Replaying on both recording versions also checks each version's recorded early decisions.

The [compatibility checks](check_count.py) reproduce the first marker failure and require a correct answer from its replacement. They compare the argument-aware decision with the full planner and verify the existing 4,732 examples, including ordinary exceptions and the final arguments. All 418 earlier giant witnesses retain their arithmetic path. The new cases include signed counts, both sides of 384, parameters assigned before a loop, keyword arguments, omitted defaults, effects and exceptions. A long default is tested only after checking that the corresponding decision is arithmetic.

## Reproduction

Use a complete source tree from this study. From the repository root, regenerate both versions of the tables in memory and compare them with the published files.

```sh
study=benchmarks/accelerator/ordinary-loops/single-count
python3.13 -IBS -bb "$study/audit.py" verify
python3.15 -IBS -bb "$study/audit.py" verify
```

For fresh observations use the [pre-measurement checkout](https://github.com/hugolikesC/speedups/tree/b7da7148791261dc4b6c755a360e183db6c2fb21) and a new destination. Before recording the corrected trial, use the [two replacements](corrected/PLAN.md) in the study folder. Record one invocation at a time and retain both passes. Clocks on another machine need a separate comparison.

```sh
out=$(mktemp -d)
for py in python3.13 python3.15; do
    for turn in 1 2; do
        "$py" -IBS -bb "$study/timing.py" --turn "$turn" --dest "$out"
    done
done
```

Each comparison contains 82,944 first calls in loaded interpreters and 4,464 timed launches. The latter use either an empty bytecode directory or one populated with other inputs. The process times include starting the interpreter, importing, decoding the arguments, answering, writing the output and exiting. They exclude generating inputs, preparing bytecode, installing software and checking the output. Operating-system file pages can already be warm. Timed children do not write bytecode.

The [source comparison](corrected/check_build.py) reconstructs the corrected dispatcher directly from the archived 0.43 bytes and the tested helper, then compares it with one or more source files or wheels. It reads the module without importing or extracting the wheel. It checks only `speedups/loops.py`. Use the release checksums for the complete archives.

~~~sh
python3 -IBS "$study/corrected/check_build.py" speedups/loops.py
~~~

This last check is specific to the matching 0.44 source tree or release wheels. Its expected dispatcher SHA-256 is `be0fed349920d3dec7b7d0ea2b7f6a343a9344e5c3d74ecf58e1e350b9e5011f`.

## Check the first answer from a release

The [isolated check](corrected/check_first_answer.py) runs `tariff(10**10, 8)` before it asks the package which method it would choose. On CPython 3.10 through 3.15 the portable 0.43.0 wheel loaded the source planner. The portable and Apple Silicon installations of 0.44.0 loaded only `speedups.accelerator` and `speedups.loops` from the package at that point. Every run returned 280,000,000,000. In the same process the check then confirmed the `powers` path for `10**12 + 17` visits before comparing the large answer with the arithmetic series formula. This checks what the program loaded and what it returned. The timing tables above use separate runs.

Run each command in a new interpreter after checking both portable wheels against the [release directory](../../../../downloads/README.md). These commands execute code from those wheels.

~~~sh
study=benchmarks/accelerator/ordinary-loops/single-count
python3 -IBS -bb "$study/corrected/check_first_answer.py" ./speedups_lab-0.43.0-py3-none-any.whl 0.43
python3 -IBS -bb "$study/corrected/check_first_answer.py" ./speedups_lab-0.44.0-py3-none-any.whl 0.44
~~~

For an installed copy, use its interpreter with `-IB -bb` and replace the wheel path with `-`. The last argument selects the expected behaviour.

# Should the planner start with your own implementation?

If you already have a correct application function, pass it as `baseline=hand` to `program.streams(...)`. That changes which method sets the calibration thresholds and handles unrecognized groups. The caller remains responsible for matching every output and for any needed validation on that route.

This [paired follow-up](PLAN.md) compares three ways of serving the same complete jobs.

| Label | Call |
| --- | --- |
| H | The handwritten application function, called directly |
| O | A tuned plan using the default reference |
| B | A tuned plan with the same handwritten function as its reference |

Start with **H/B for the first four jobs including setup**. Above one favors B. O/B compares the planners, and H/O checks the default against handwritten Python. OB and BO identify the order in which the two plans were trained. Each order reuses the same jobs and has separate calibration, warmups and held calls. A plan choosing its reference can still lose to H through the cost of dispatch.

## Results

Calling the handwritten function directly won every first cycle including setup. Across both training orders and both interpreters, giving the planner that function reduced total time after setup by 7.82–8.61% on the portable mix and 13.40–17.60% on the smaller native mix, relative to the same function called directly. Only 3 to 6 of the 20 portable jobs individually won. The [paired results](RESULTS.md) show every job and setup cost. The [secondary projection](POOLED.md) adds up the time to recover those costs for a fixed mix, including a separate calculation that charges for compilation and loading.

## Inspect and reproduce

Run from `benchmarks/accelerator/baseline`. Keep the sibling [streams](../streams/) folder in place. Its original examples, protocol and runner supply checked helpers. The paired study has its own lock, fresh seeds, records and report. The following commands need only Python 3.10 or later and the local files.

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json
python3 -I -B -S pooled.py
```

The checks exercise both fit orders, synthetic costs, loss reporting and deliberate record corruption. Verification recomputes source and input identities, oracle answers, selection rules, profiles, dispatch and balanced schedules. It checks consistency of recorded durations. A recording alone cannot establish that physical timings are accurate.

To exercise the package, use a trusted local checkout containing commit `0702bf060d764d5d9f6bb4b10b764a713b09c354`. The runner uses a local Git archive and imports an isolated, hash-checked copy. Alternatively supply `--source PATH` to the package check or driver, where PATH is the exported `speedups/` directory containing that commit's Python modules and `fused.c`.

```sh
python3 -I -B -S -bb check.py --package
python3 -I -B -S driver.py --check
python3 -I -B -S driver.py --replay py313.json py315.json
```

The package check uses simulated calibration clocks. The driver check runs the training controls. Replay restores both profiles and runs the training controls and all three live methods on every held job without taking new timings. Records including the native section require a C11 compiler, matching headers and regular GIL CPython on macOS or Linux. Replay rebuilds the extension in a temporary directory. For native self-checks use `check.py --native` or `driver.py --check --native`.

## New measurements

Use the supplied `sources.json`. To register an unregistered copy, run `python3 -I -B -S driver.py --freeze` once. Choose fresh output paths. On the same quiet host, run the two builds sequentially with the environment hash seed enabled.

```sh
PYTHONHASHSEED=591703 python3.13 -B -S driver.py --measure --native --out local313.json
PYTHONHASHSEED=591703 python3.15 -B -S driver.py --measure --native --out local315.json
python3 -I -B -S driver.py --verify local313.json local315.json
python3 -I -B -S driver.py --replay local313.json local315.json
python3 -I -B -S tables.py local313.json local315.json --out local-results.md
```

Omit `--native` on both measurements for portable-only results. Compilation and loading are shown separately. The test assumes all frames are available at dispatch. The inputs are fresh samples from previously studied synthetic application families. Cycle projections assume unchanged work and costs.

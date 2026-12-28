# Recipe-specific whole-job selection

[Paired results](RESULTS.md) · [3.13 recording](py313.json) · [3.15 recording](py315.json) · [Grouping functions](features/)

Per-recipe grouping reduced the summed steady times against the reference by about 16% on CPython 3.13 and 15% on 3.15. Fitting these choices took about four seconds over all 99 recipes on this machine. At those measured rates, it would take 107 and 118 repetitions of the local-plus-turnover cycle respectively to recover setup. On the first cycle, including calibration, the plain reference won all 99 comparisons on each build.

The grouping functions were written after reading their individual applications. They are a test of what a developer can contribute. For the visible checks, run `python3 -I -B -S -bb check_features.py`. On seeds 1 and 2 the functions separated all 99 local examples from their turnover examples on CPython 3.10, 3.13 and 3.15. Fresh seed performance measures the same generators on a single shared arm64 Mac. These conditions limit the meaning of the high separation rate.

This paired extension uses the [sibling selection runner](../selection/) and the supplied Boolean functions in `features/`. The [plan](PLAN.md) specifies the seeds, comparison and accounting. The scripts use the Python standard library. Run them from this directory. The self-test needs only the sibling Python helpers. It uses generated examples, a simulated tuner and scripted durations.

```sh
python3 -B -S selftest.py
export PYTHONHASHSEED=280173
```

A local checkout containing the [pinned commit](../selection/pinned.py) supplies the exact package and published recipes via a local Git archive. No network access is required. Alternatively, pass `--source DIR` to each source-dependent command, where DIR contains the pinned `speedups/` directory and `benchmarks/accelerator/recipes/` tree including its original `sources.json`. A checkout with a different package fails validation. Use trusted source files only.

For a new study create the lock once. Omit this command when the distributed manifest exists.

```sh
python3.13 -B -S locality.py --freeze
```

Optional untimed validation exercises training only. Supply one slot after `--check` to restrict it. Run the two builds separately on a quiet computer with unused output paths.

```sh
python3.13 -B -S locality.py --check
python3.13 -B -S locality.py --measure --out py313.json
python3.15 -B -S locality.py --measure --out py315.json
```

Verification and reporting read the locked local sources and records. They run no recipe or feature code and require no archive. The report shows the paired denominator and all failed slots, including valid records of unsuccessful runs. Replay executes the pinned jobs again with the recorded calibration times, checking every held pass and the exact logical evidence. It collects no new timings.

```sh
python3.13 -B -S locality.py --verify py313.json py315.json
python3.13 -B -S report.py py313.json py315.json > RESULTS.md
python3.13 -B -S locality.py --replay py313.json
python3.15 -B -S locality.py --replay py315.json
```

Each record stores raw durations in nanoseconds. For each job, row 0 of `ns` is the discarded warm-up. Match each later row with the corresponding `order` array. The three fit receipts include per-example timings, trained routing decisions and setup components. Source checksums can detect drift. Replaying evidence does not certify elapsed times.

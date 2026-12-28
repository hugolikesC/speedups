# Replaying complete byte snapshots

Read the [plan](PLAN.md) for the selection rule, seeds, scope and limits. Python 3.10 or later suffices for the standard-library checks. The recorded runs use regular CPython 3.13 and 3.15. Use a trusted checkout. Engines and application generators execute local Python code.

## Interface

A sample is `(scan, merge, documents)`, with a list of plain byte strings. The client calls `engine = make(scan, merge)`, then `engine.apply(data)` once per snapshot. Each call must return exactly `scan(data)`. All saved answers remain valid. For example, given `scan = len` and addition as the merge, the snapshots `b"car"`, `b"cart"` and `b""` must produce 3, 4 and 0. A general engine cannot assume a length computation. Summaries are opaque and may include tuples, booleans, integers, bytes or nulls. A specialist can exploit one specific application.

## Reproduce from this directory

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S -bb trial.py --audit
python3 -I -B -S -bb trial.py --check development
```

The first command uses only development smoke seeds 1 and 2 and synthetic clock readings. The audit exercises seven general methods. The stage check runs all eight methods without clocks. On an original run, create the method manifest with `python3 -B trial.py --freeze` once, before measuring development. Files are created exclusively. Keep an existing manifest when verifying published data.

Run the development command under each interpreter. Use a fresh output path if the canonical file is present.

```sh
PYTHONHASHSEED=280173 python3.13 -B -S trial.py --measure development --out development-313.json
PYTHONHASHSEED=280173 python3.15 -B -S trial.py --measure development --out development-315.json
python3.13 -I -B -S trial.py --choose development-313.json --out choice.json
```

Retain the verified 3.13 development record and its published decision at the canonical paths before running any test command. Measuring requires the hash seed to reach the interpreter. Omit `-I` and `-E` for that step.

```sh
python3 -I -B -S -bb trial.py --check test
PYTHONHASHSEED=280173 python3.13 -B -S trial.py --measure test --out test-313.json
PYTHONHASHSEED=280173 python3.15 -B -S trial.py --measure test --out test-315.json
python3 -I -B -S trial.py --verify development-313.json development-315.json test-313.json test-315.json
python3 -I -B -S trial.py --replay test-313.json test-315.json
python3 -I -B -S tables.py > RESULTS.md
```

Verification regenerates inputs, reference outputs, source identities, schedules and instrumented work using the local implementations. Replay also checks each ordinary engine's replies and independently counts work with callback wrappers. Both run outside clocks. The report checks cross-runtime agreement. The input and output digests cover each byte string or encoded summary prefixed by its eight-byte big-endian length. The checks detect mismatches with the frozen inputs and record structure. No digest proves elapsed time.

The harness materializes one generator result and retains each run's replies through release. Whole scans the supplied bytes once per run. Extra work for validation and replay grows with the streams and implementations tested. This protocol covers already supplied snapshots in a running process. It excludes reading documents from storage, transport, creating the source snapshots and measuring memory.

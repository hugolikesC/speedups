# Native TopK on complete online rankings

A service maintains a leaderboard. Each update replaces scores for a batch of IDs, and subscribers need the first k IDs in exact order after every batch. How much does maintaining that front of the ranking buy once both alternatives can also use C?

The [protocol](PLAN.md) fixes Front before measurement. Rebuild and Order are two matched strategies in the same extension. Five Python controls include the existing TopK implementation, a full sort, a heap, a previous incremental method and a specialist for each application. The known and fresh panels use separate generators and are reported separately.

## Application API

Each `CODE/workload.py` supplies `cases(seed)` and `special(initial, k)`. A minimal application might expose the following interface.

```python
def cases(seed):
    initial = tuple((seed + i) % 17 for i in range(256))
    edits = ((), ((9, 22), (2, 22)), ((2, -1),), ())
    return {"Example leaderboard": (initial, 5, edits)}

class special:
    def __init__(self, initial, k):
        self.scores = list(initial)
        self.k = k

    def apply(self, batch):
        for i, score in batch:
            self.scores[i] = score
        ids = sorted(range(len(self.scores)), key=self.scores.__getitem__, reverse=True)
        return tuple(ids[:self.k])
```

This small example demonstrates the contract. Applications in the comparison supply their own competitive online algorithms. Empty batches still emit a complete reply. At equal scores the smaller ID wins. Every ID appears at most once per batch. See the [plan](PLAN.md) for the dimensions and exact score bounds.

## Check the driver

Run from `benchmarks/general/applications/native/` in a trusted checkout. The following command needs only Python 3.10 or later and its standard library.

```sh
python3 -I -B -S -bb -X dev check.py
```

The smoke test uses synthetic applications, a fake build and loader, and integer counters. It checks all eight call paths, validation boundaries, simultaneous maximum work limits, saved output and tie handling, release, schedules, mock recordings, missing and failed applications, drift and replay. No real workload or extension is loaded.

## Reproduce existing records

The default fresh sources are `CODE/workload.py` below this directory. Add `--held-directory PATH` to specify another directory with identical subfolders. Known applications always use the parent directory. Verification and reporting check source bytes, the lock, panel, field bounds, method alignment and exact schedules without compiling or executing applications.

```sh
python3 -B -S driver.py --verify known-313.json known-315.json fresh-313.json fresh-315.json
python3 -B -S tables.py --check RESULTS.md
```

Replay requires a regular GIL CPython build, the corresponding development headers and a C11 compiler supported by the [build helper](../../../../speedups/fasttop.py). It executes trusted Python and C code. Use the recorded interpreter for version-specific failures.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --replay known-313.json fresh-313.json
python3.15 -B -S driver.py --replay known-315.json fresh-315.json
```

Replay rebuilds the extension in a temporary directory, regenerates each job and its oracle, and checks all methods without taking timings. A successful application replays one pass per method. A failed one repeats the full schedule until the reported failure. Raw durations cannot be authenticated by a digest or replay.

## New recording

Use a fresh copy without prior evidence files. Complete the native implementation and independent safety checks first. Each panel needs an inventory of the expected code directories. Freeze the sources **once** before opening any fresh application. If fresh submissions are elsewhere, append `--held-directory "$HELD"` to the freeze command. Keep specifying that directory on fresh commands or stage the unchanged files at their default paths.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --freeze
python3.13 -B -S driver.py --check --panel known
python3.13 -B -S driver.py --measure --panel known --out known-313.json
python3.15 -B -S driver.py --measure --panel known --out known-315.json
python3.13 -B -S tables.py --panel known > KNOWN.md
```

Known-only checks and measurements can run with no access to the fresh folders after the freeze. The primary method remains fixed. Proceed to confirmation without modifying the sources.

```sh
python3.13 -B -S driver.py --check --panel fresh
python3.13 -B -S driver.py --measure --panel fresh --out fresh-313.json
python3.15 -B -S driver.py --measure --panel fresh --out fresh-315.json
python3.13 -B -S tables.py > RESULTS.md
```

Each check uses visible seeds 1 and 2. For one slot use `--check A --panel fresh`. A visible failure exits unsuccessfully. For measurement use separate processes in sequence on the same quiet arm64 Mac. Leave Python environment handling enabled for the fixed hash seed. Output paths must be new. A measurement records application failures and continues with the remaining assignments. Inspect the incomplete entries even if the command succeeded. The tables command accepts either a panel, all four default records or explicit pairs of recording paths.

## Interpret the evidence

The helper's `build(empty_directory)` and `load(binary_path)` are measured separately once per recording. Construction uses the returned factory with `(initial, k, mode)`. A user already holding a loaded library pays the per-job costs. A process that compiles for a single job also pays setup, which can dominate short tasks. Import and temporary directory management are outside these observations.

The driver executes the pinned Python sources from the checkout with the package context needed by `importlib.resources`. The freeze covers ranking.py, fasttop.py, _native_build.py, top.c, AP, the [parent application controls](../app_trials.py), this driver, checks, tables, plan and both source inventories. It excludes the general package initializer, compiler, runtime and system headers. Use a trusted, consistent checkout and toolchain.

Each JSON file contains `record` and the SHA-256 of the sorted compact ASCII JSON for that record. The initial `order` row gives the excluded warmup sequence. Subsequent rows align with `ns` by position. Every timing cell is `[full, first]` in nanoseconds. Input hashes use the ASCII representation of the complete payload. Output hashes frame each ASCII answer tuple with an eight-byte big-endian length. Matching during execution checks full replies and strict types. The report uses only paired applications with matching labels, inputs and outputs on both builds.

# First-call study for two-stage maps

Can a batch save work when every raw input differs but the first callback can produce repeated values? The [plan](PLAN.md) fixes a paired comparison of two public methods with a direct pipeline, a dictionary of intermediate values and a handwritten application method.

Each application supplies a tuple of distinct inputs. In the unique shape every intermediate differs. In the collapsed shape each occurs sixteen times after the input shuffle. All five methods must return the complete ordered tuple. Both shapes contribute equally many jobs to the primary elapsed-time sums. A slow application can have a large effect on the sums. The report also shows paired outcomes, alternative controls, losses and the sensitivity to different seeds.

The clock starts after imports, input construction and creation of fresh module namespaces. It includes choosing a strategy, invoking the actual callbacks and constructing the full reply. The native extension has already been loaded. See the [installed-wheel study](../installed/PLAN.md) for a different boundary that includes launching Python.

## Verify an archived study

Run from this directory. CPython 3.10 or later with the standard library is sufficient. The verifier reads the registered application sources as bytes. It does not execute those sources or load Speedups, a wheel, Git history or a network service.

```sh
python3 -I -B -S check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json --check RESULTS.md
python3 -I -B -S tables.py py313.json py315.json --jobs A
```

`check.py` uses synthetic fixtures to exercise admission, missing entries, position and adjacency balance, caller lookup boundaries, input separation, wrong answers, replay, malformed records and arithmetic. `--verify` validates source and input registrations, all method orders, the wheel references, timing fields and matched population. `--jobs` prints one complete matched application's raw results. To rebuild the tables use `--out NEW.md` in place of `--check RESULTS.md`.

The files use canonical JSON with a SHA-256 digest of each payload. A successful check establishes internal consistency. It cannot authenticate the origin of timings or code. Re-execution below also reconstructs the actual input values, intermediate values and complete replies.

## Replay without measuring

Execution requires trusted registered application code and the exact pinned local native wheels, in addition to regular GIL-enabled arm64 macOS CPython 3.13 and 3.15. Use the correct interpreter for each wheel. Set `W313` and `W315` to the local file paths. The [registry](sources.json) identifies the package revision, Python and C source hashes, filenames, wheel hashes and extension hashes. The driver stages the verified package files in a new temporary directory. It does not compile native code or install packages.

```sh
python3.13 -I -B -S driver.py --check --wheel "$W313" --only A B C
python3.13 -I -B -S driver.py --replay py313.json --wheel "$W313"
python3.15 -I -B -S driver.py --replay py315.json --wheel "$W315"
```

`--check` can run selected admitted applications with no study clock. `--replay` re-executes the full panel for a previously verified record without recording durations. It compares registration drift, successful calls and failure categories with those originally recorded. Use trusted source files and wheels. The loader executes local Python and native code with the current process's permissions.

## Record another paired run

Use a quiet Mac. Run each command sequentially with no other performance measurements. The fixed Python hash seed requires the interpreter to honor its environment, so use `-B -S` without `-I` or `-E` for these two commands. Keep garbage collection enabled and use a regular build with no optimization flag. Use new file names for each recording.

```sh
PYTHONHASHSEED=604129 python3.13 -B -S driver.py --measure --wheel "$W313" --out new313.json
PYTHONHASHSEED=604129 python3.15 -B -S driver.py --measure --wheel "$W315" --out new315.json
python3 -I -B -S driver.py --verify new313.json new315.json
python3 -I -B -S tables.py new313.json new315.json --out new.md
```

The paired orders reverse across builds. Only applications with all five successful results for every job on both builds contribute to the sums. A failed or missing application appears in the exclusion ledger. A clock error or reused caller input invalidates the recording. Caller strings and bytes are rebuilt without hashing the copies. Single-character strings and single-byte values receive an additional copy since some Python versions return shared singletons. All five tuples stay alive until the checks confirm that no raw text or bytes object was reused.

## Recreate the lock

Use a separate directory with the same study scripts, plan and `entries/<slot>/application.py` files but no existing `sources.json`. Set `REVISION` to the full package commit hash recorded in the original registration and `PACKAGE` to that revision's `speedups` directory. Supply the same trusted wheel files in interpreter order.

```sh
python3.13 -I -B -S driver.py --freeze "$W313" "$W315" --package "$PACKAGE" --revision "$REVISION"
```

This step registers the full application inventory, source and wheel identities, assignments, inputs, intermediate values and reference answers before measuring. It executes the applications to construct the reference. It does not execute the native extension. The revision argument is a provenance label supplied by the operator. Compare the resulting registry byte for byte with the published one. A changed package, application or rebuilt wheel requires a separate registration and separate records.

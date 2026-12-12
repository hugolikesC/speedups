# Memory across narrow and wide nested queries

Follow the [allocation plan](PLAN.md) from this directory in a complete
checkout. The full matrix contains 18 cases for each of six engines.
Use regular GIL-enabled CPython 3.10+ on macOS or Linux, a C11 compiler
and matching Python headers for collection.

```sh
python3 -I -B -S driver.py --quick --measure smoke.json
python3 -I -B -S driver.py --measure allocations.json
python3 -I -B -S driver.py --verify allocations.json
python3 -I -B -S driver.py --report allocations.json > allocations.md
```

Use fresh output names. Only `--measure` builds or loads native code.
It compiles locally and runs one isolated worker per method. The worker
uses the [original synthetic measurement](../../memory/probe.py) with
automatic cyclic collection disabled and a new trace for each case.
No Git history, network, application recordings or timing steps are needed.

Verification and Markdown reporting run offline without binaries. They
recognize the saved mode automatically. Adding `--quick` to either command
requires a smoke record. Keep the same versions of the six C sources, both
build helpers, compiler driver, probe, plan and this driver. The checks
compare their hashes, validate the record checksum and matrix, regenerate
root and answer hashes, and check affected roots, release flags and peak
relationships. Distinct binary hashes identify the temporary artifacts.
Without rebuilding, the offline check cannot authenticate those artifacts
or independently reproduce the measured allocations.

## Reading the tables

The main table shows live traced bytes after dropping the first output.
Compare sparse and dense requests at the same possible question count.
The larger sparse case touches only 128 questions out of 65,536. A single
edit changes exactly one of its 32 answers. The 64-input sparse case in
the full matrix changes four answers because several chains read slot 0.

The second table includes the highest traced usage through engine release.
The final table summarizes the largest readings by checkpoint across cases.
The JSON keeps every checkpoint, both peak values and the shallow size of
each reference tuple. Each engine must also pass a separate correctness and
immediate release check. Small residual counts can include interpreter
bookkeeping. Native memory allocated outside CPython's traced allocators
may be invisible. No operating-system memory figures are collected.

# Application comparisons

Run from this directory in a trusted checkout. The default input layout is `CODE/workload.py` under this directory. Use `--held-directory PATH` on any driver or tables command to select a different directory containing the same target subdirectories. The path itself never enters the evidence.

## Software checks

```sh
python3 -I -B -S -bb check.py
python3 -I -B -S -bb driver.py --check
python3 -I -B -S -bb driver.py --check A
```

The first command uses only disposable synthetic modules and mock counters. It tests both interfaces and the full CLI, including failures, exact types, position balance, source changes, replay, timing layout and a 99-target file-size check. The other commands run the staged applications with visible seeds 1 and 2, across all submitted slots or one specified code. A visible failure exits nonzero.

## Create or reproduce evidence

Stage both public package modules, both prior engines, the driver and all submissions before creating a study. On a **new** study only, commit to these sources with `python3 -B driver.py --freeze --held-directory PATH`. This creates `freeze.json` exclusively beside the driver. Keep the published freeze when reproducing results. A different path with identical contents is fine. Any source or occupancy change invalidates the freeze.

For the standard layout the recording and replay commands are as follows. Choose unused output filenames for fresh recordings.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --measure --out py313.json
python3.15 -B -S driver.py --measure --out py315.json
python3 -I -B -S driver.py --verify py313.json py315.json
python3.13 -B -S driver.py --replay py313.json
python3.15 -B -S driver.py --replay py315.json
python3 -I -B -S tables.py py313.json py315.json > RESULTS.md
```

Measurements require the interpreter to honor the hash seed. Leave `-I` and `-E` off for those calls. Run both processes separately on the same quiet machine. The driver writes progress to stderr. A comparison failure is kept as a diagnostic in the recording so other applications can proceed. A successful save means that the record passed structural verification. Inspect the failure register for missing or invalid targets.

`--verify` checks the freeze, digest, field structure, slots, bounds and balanced orders without executing the submitted code. `--replay` regenerates the inputs and references, checks the split law and runs every implementation outside clocks. Successful slots replay one pass. Failed slots repeat the original schedule until the observed failure. Use the same interpreter for reproducing version-specific failures. `--report py313.json py315.json` on driver.py is equivalent to the tables command. With no arguments, tables.py uses the canonical filenames.

## Record layout

The outer object has `record` and its SHA-256 over compact sorted ASCII JSON. The record identifies the freeze and runtime. Its `entries` cover every code, including missing and failed submissions. A valid entry has a public application label and two `jobs` indexed by decimal seed. Input and output digests use SHA-256. Rank input uses the ASCII tuple representation. Snapshot input uses raw bytes. Snapshot and rank answers use ASCII representations after exact type checks. Each ordered sequence of snapshots or answers is framed with its individual eight-byte big-endian lengths.

The initial `order` row is warmup. Each `ns` row aligns with the following order row, and each cell stores `[full, first]` durations for that method in nanoseconds. The full interval includes the first reply. Both intervals start before instance construction. The report compares the same jobs between package and controls before aggregating. See [PLAN.md](PLAN.md) for exact definitions and limitations. Checksums verify consistency only. They cannot authenticate elapsed times.

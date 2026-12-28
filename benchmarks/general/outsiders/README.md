# Run 99 programs on independent inputs

Each target gets an ordinary application and an adverse workload.
Compare the existing optimized method with its direct and strong
controls, an independent challenger and the new application's own
specialist. The [plan](PLAN.md) fixes the methods, seeds, schedule,
handling of errors and interpretation of the ratios.

Work in this directory with a trusted checkout and the Python
standard library. Only the freeze command reads submitted sources
without executing them. The toy test builds its own programs in a
temporary directory. Use Python 3.10 or later for that test.

## Reproduce a complete recording

Set the two interpreter commands to local installations. The default
report reads the manifest and two JSON files from this directory.

```sh
py13=python3.13
py15=python3.15
export PYTHONHASHSEED=280173
python3 -I -B -S -bb check.py
"$py13" -B trial.py --verify py313.json
"$py15" -B trial.py --verify py315.json
"$py13" -B trial.py --replay py313.json
"$py15" -B trial.py --replay py315.json
"$py13" -B tables.py
```

Verification checks the source pins, seeds, coverage, complete
reference and method outputs on the first pass, recorded statuses,
orders and valid timing prefixes. Any recorded failure after warmup
triggers a full untimed replay for that target. Use `--replay` for all
eleven calls of every available method on every successful job. It
uses no clock. Neither operation can prove the reported times were
observed or that a program is pure. The report verifies the two
records in its current interpreter. If a failure cannot be reproduced,
keep the record and investigate the discrepancy before combining runs.

## Start a new recording

Use a clean copy. The following commands write new files only.

```sh
"$py13" -B trial.py --freeze
"$py13" -B trial.py --check
"$py15" -B trial.py --check
"$py13" -B trial.py --measure --out py313.json
"$py15" -B trial.py --measure --out py315.json
"$py13" -B tables.py --out RESULTS.md
```

During freeze the optional `--held-directory PATH` locates applications
at `PATH/LETTER/workloads.py` and `--rival-directory PATH` locates
challengers at `PATH/LETTER/competitor.py`. These options read hashes
only. Use the expected [relative paths](PLAN.md) for every pinned file
before checking, measuring or replaying. Any missing role gets a null
pin. Later additions cannot fill a null pin in a frozen recording.
An alternate `--manifest FILE` works on every command, including tables.
Two seeds are determined by the frozen inventory. Do not search among
manifests or measurements.

The untimed check visits every requested target. It exits with status
one after reporting findings beyond a missing challenger. Investigate
and preserve findings. Measurement records reproducible failures and
continues with the remaining methods and jobs. Do not replace a failed
implementation. Use a regular CPython build with collection enabled
and the hash seed above, without `-I`, `-E` or `-O`, for measurements.

## Split a recording

For shorter runs choose a partition before measuring. Use these
commands instead of the two whole-run commands above. Each batch
covers a contiguous slice of the 99 assignments. Keep successful
batches, run sequentially and never mix overlapping records.

```sh
for i in 1 2 3
do
  "$py13" -B trial.py --measure --batch "$i/3" --out "py313-$i.json"
done
for i in 1 2 3
do
  "$py15" -B trial.py --measure --batch "$i/3" --out "py315-$i.json"
done
"$py13" -B trial.py --verify py313-*.json
"$py15" -B trial.py --replay py315-*.json
"$py13" -B tables.py py313-*.json py315-*.json --out RESULTS.md
```

The report requires a complete, disjoint partition for each runtime.
It checks the manifest, batch count and interpreter identity. The
partition may differ between runtimes. Records and Markdown reports
are limited to four million bytes per file.

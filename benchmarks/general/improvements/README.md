# Testing redesigned algorithms on matched inputs

Each of 99 redesigns competes with its own original algorithms, a separately written rival and, on transfer, the application's specialist. Every control and the redesign run on the same complete input. The [plan](PLAN.md) fixes the thresholds, stress cases, ordering and interpretation. No old elapsed times enter these comparisons.

## Check a published run

Run here in a **trusted** checkout. Verification executes the enrolled Python code. No extra packages are required. Use ordinary GIL CPython with a fixed hash seed for the replay commands.

~~~sh
python3 -I -B -S -bb check.py
export PYTHONHASHSEED=280173
python3 -B -S trial.py --verify records/*.json
python3 -B -S trial.py --replay records/*.json
python3 -B -S tables.py --check RESULTS.md
~~~

The stand-alone checks use temporary toy programs and a counting function in place of a clock. They cover balances, exact qualification and ties, a late type mismatch, incomplete submissions, changed timings or answers, duplicate batches, cross-build inconsistency and source drift. They read no enrolled program or recording.

`--verify` rechecks all pinned source files, input and answer identities, the complete order matrix, valid timing prefixes and the excluded first pass. A failed scored pass triggers a full untimed replay of that target. `--replay` repeats every scheduled call outside the clock. Neither mode can authenticate reported nanoseconds, detect shared algorithmic mistakes or enforce every source-level restriction. `tables.py` runs the verifier, emits Markdown to standard output and accepts explicit batch filenames under this directory. If a batch is absent its codes appear as incomplete. Use a full set before interpreting coverage.

## Record a new experiment

Use a separate source-only copy to preserve the published files. Place the following modules at paths relative to this directory.

| Source | Exports |
| --- | --- |
| `../programs/CODE/trial.py` | `label`, `cases`, `direct`, `strong`, `optimized` |
| `../challenge/CODE/competitor.py` | `competitor` |
| `../outsiders/CODE/workloads.py` | `label`, `cases`, `special` |
| `CODE/improved.py` | `improved` |

Each method takes one payload. The input and result must use the exact immutable literal types in the plan. No method may save answers or retain a data-dependent cache across calls. All preparation belongs inside the call. Use `--freeze` once to pin all available sources to `sources.json`. If redesigns are held separately, `--freeze --held-directory ROOT` reads the bytes of `ROOT/CODE/improved.py`. Place the identical files at the listed in-tree locations before any subsequent command.

Set `PY313` and `PY315` to the 3.13 and 3.15 executables on the chosen Darwin arm64 host. The visible smoke pass uses seeds 1 and 2. It exits nonzero for missing or failed methods. Inspect and retain those findings without changing frozen entries. Use `--check CODE` for a single target. Run each measurement as a fresh process with one batch active at a time.

~~~sh
export PYTHONHASHSEED=280173
"$PY313" -B -S trial.py --freeze
"$PY313" -B -S trial.py --check
~~~

After the check, record the planned comparisons. The example uses nine batches of eleven targets per build. Alternatively use eleven batches of nine with `--batch I/11` throughout. Each batch includes both stages and all methods. New recordings must be below 3,000,000 bytes and may only be created at unused paths.

~~~sh
mkdir records
for i in 1 2 3 4 5 6 7 8 9
do
  "$PY313" -B -S trial.py --measure --batch "$i/9" --out "records/py313-$i.json" || exit 1
done
for i in 1 2 3 4 5 6 7 8 9
do
  "$PY315" -B -S trial.py --measure --batch "$i/9" --out "records/py315-$i.json" || exit 1
done
"$PY313" -B -S tables.py > RESULTS.md
~~~

## Reading the records

The manifest assigns one source hash per role, with null for an absent file. The record stores its own digest, the manifest digest, build, batch, coverage and per-target evidence. Each job name has four parts, code, stage, family and seed. Digits in `order` index the zero-based warmup list in the plan. A method's `ns` array includes the excluded first pass and the successful prefix of scored calls. A diagnostic ending in `@0` denotes setup or warmup, `@1` the first scored pass. For a wrong complete result the diagnostic includes its literal digest. Job-level evidence includes the full reference's digest and byte length where available.

The register includes every assigned code. Missing, incorrect or inconsistent evidence cannot complete a stage. A repeated pair of inputs excludes the Original stage. A Transfer repetition retains both planned weights and carries a warning under that panel's original convention. Individual control rows use each build's eligible jobs. Look at the paired denominator and the weakest family before treating a rank as meaningful. Very short calls and one unusually favorable setting can inflate a ratio.

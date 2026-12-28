# Test two frozen optimizers on independent applications

The [plan](PLAN.md) fixes 50 READ and 49 FIND slots, two traffic kinds
and two seeds. READ reuses results by the fields that a computation
actually observed. FIND builds an index for revisited positions. The
two optimizers keep their original [READ](../ideas/CL/experiment.py)
and [FIND](../ideas/CE/experiment.py) implementations.

Use only a trusted checkout. Work from this directory with ordinary
CPython and the standard library. Use 3.10 or later for the toy tests.
Set the interpreter commands to the local 3.13 and 3.15 installations.

## Replaying saved records

```sh
py13=python3.13
py15=python3.15
export PYTHONHASHSEED=280173
python3 -B check.py
"$py13" -B trial.py --verify py313.json py315.json
"$py13" -B trial.py --replay py313.json
"$py15" -B trial.py --replay py315.json
python3 -B tables.py
```

The toy checks use temporary programs and artificial clock values.
Verification checks the source and manifest hashes, regenerates every
included job, its reference answers and the optimizer's callback counts,
and checks schedules and timing fields. Replay also calls all four
methods once without clocks. Both execute code from the checkout.
The report verifies that the two runtime records agree on evidence.
This cannot prove that timings were observed, that callbacks are pure
or that a specialist handles inputs beyond the checked cases.

## New enrollment

Use a separate clean copy. Each application is a self-contained
`LETTER/workload.py`. Freeze writes a new `sources.json` without
executing any application. With no override it looks under this directory.
A separate source directory can keep applications closed while their
hashes are fixed. For example, with a path set in `HELD` run

```sh
python3 -B trial.py --freeze --held-directory "$HELD" --manifest intake.json
```

Only relative assignment codes, interface, hashes and status information
are recorded. Copy the matching included files into their letter folders
before running `--check --manifest intake.json`. The manifest option is
available on all commands including tables. Keep interim manifests.
Additional slots require a new manifest. To register a contract rejection
supply `--reject CODE=lowercase-reason` once per excluded code when
freezing. Use an explicit reason without spaces or personal information.
Missing slots are automatic. Rejected and missing slots never run.
Every included source must exist and match its hash. A rejected record
remains auditable by hash even when the source is withheld.

## Record once enrollment closes

```sh
python3 -B trial.py --freeze
"$py13" -B trial.py --check
"$py15" -B trial.py --check
"$py13" -B trial.py --measure --out py313.json
"$py15" -B trial.py --measure --out py315.json
python3 -B tables.py --out RESULTS.md
```

Use any necessary source override and rejection flags again on the final
freeze. The commands refuse to replace existing files. Do not use
`-I`, `-E` or `-O` during measurement. The check visits each included
program and reports failures. Any wrong output during measurement aborts
the run without publishing a partial matrix. Use one frozen manifest for
both interpreters. Each record covers at most 396 jobs and each file is
limited to four million bytes. Programs are processed one at a time.

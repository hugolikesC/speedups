# Reproduce the Accelerator recipes

[Full results](RESULTS.md) · [CPython 3.13 timings](py313.json) · [CPython 3.15 timings](py315.json) · [Source lock](sources.json)

Of 99 complete examples, 36 beat their plain Python solutions on both builds under local changes. Only two did so on both builds with high turnover. A workflow that combines two engines still has to pay for both, including any conversion between their representations. The measurements use the frozen release, so newer features require a fresh comparison.

Each version ran in nine groups on a shared macOS arm64 host. Timed project jobs held an exclusive lock and the starting interpreter alternated. Timing noise remains possible. Each recording passed an untimed answer replay and both builds produced the same report.

Each slot contains one deliberately designed combination of operations. Its author supplies a Python reference, an integration using the public engine and a pair of input generators. The [protocol](PLAN.md) explains the comparisons, timing boundary and exclusions. Auto uses the default engine. Policy asks that same integration for the direct strategy. Python is the separate ordinary program.

These commands use the standard library and the included v0.17.0 sources under `frozen/speedups/`. Run them in this directory. No installation, compiler or extension is required. Review trusted Python sources before executing examples. The digest checks compare files with the manifest and do not make arbitrary Python safe to execute.

## Review recorded results

Use Python 3.10+ for the synthetic protocol tests and offline checks. The self-test uses temporary stand-ins, a mock engine and a counter, including wrong nested types, a failure on the fresh input, source changes, joins and report verification. The offline verifier checks file integrity, runtime pins, slot coverage, schedules and durations without importing the recipe modules or the frozen package.

```sh
python3 -I -B -S check.py
python3 -I -B -S driver.py --verify admit313.json admit315.json py313.json py315.json
python3 -I -B -S tables.py --check RESULTS.md
```

Replay actually executes the examples with clocks disabled. Use the matching builds and hash seeds. Replay checks each complete output against the authored ordinary answer, then checks the resulting digests, statuses and diagnostics against the record. Each admission file can be replayed on its own. Timing replay needs both admission files.

```sh
PYTHONHASHSEED=280173 python3.13 -B -S driver.py --replay admit313.json py313.json
PYTHONHASHSEED=813941 python3.15 -B -S driver.py --replay admit315.json
PYTHONHASHSEED=280173 python3.15 -B -S driver.py --replay py315.json
```

## Create a new recording

Use a clean copy containing the scripts, plan, frozen Python package and the `CODE/example.py` files. Start without old JSON evidence. The recording target is regular GIL CPython 3.13 and 3.15 on one arm64 Mac. Run with ordinary environment handling so the requested hash seed takes effect. The initial freeze only hashes files. Provide any predetermined review exclusions with repeated `--reject 'CODE=public reason'` options on that command.

```sh
set -e
python3.13 -B -S driver.py --freeze
PYTHONHASHSEED=280173 python3.13 -B -S driver.py --check
PYTHONHASHSEED=813941 python3.15 -B -S driver.py --check
```

The checks write `admit313.json` and `admit315.json`. Compare these using the offline verifier or inspect the records before proceeding. Only entries with matching successful admission on both builds proceed. Exceptions or agreement failures stay visible in the records. Preserve those three initial JSON files and the pinned sources.

The following loop runs serially, eleven examples per part, alternating the interpreter that starts each pair. Keep the host quiet. Each measurement output needs an unused name. A joined file retains the component digests, so offline checking can recover their identities without keeping all the parts alongside it.

```sh
set -e
export PYTHONHASHSEED=280173
for i in 1 2 3 4 5 6 7 8 9
do
  if [ $((i % 2)) -eq 1 ]
  then
    versions="3.13 3.15"
  else
    versions="3.15 3.13"
  fi
  for v in $versions
  do
    tag=$(printf "%s" "$v" | tr -d .)
    "python$v" -B -S driver.py --measure --batch "$i/9" --out "part$tag-$i.json"
  done
done
python3.13 -B -S driver.py --join part313-*.json --out py313.json
python3.15 -B -S driver.py --join part315-*.json --out py315.json
python3.13 -B -S driver.py --verify admit313.json admit315.json py313.json py315.json
python3.13 -B -S tables.py > RESULTS.md
```

For an unsplit comparison omit `--batch`, name the two measurement files `py313.json` and `py315.json` directly and skip joining. Use identical partitioning on both builds. The report checks the full evidence again. Per build, a complete panel has 198 jobs with 20 warm-up and measured calls each, plus verification, generation and admission work.

## Inspect one job

Each JSON file has `data` and the SHA-256 of its canonical JSON encoding. In a timing file, `data.rows.A.jobs.local` is the local workload for an admitted slot A. A successful job includes payload and reply sizes, frame count, representation digests and method orders. Read the five `ns` arrays from left to right using the corresponding `order` strings. Digits 0 through 3 mean Python, Auto, Reuse and Policy respectively. Ignore row zero for medians. Failures have a short stage and reason. Blocked slots refer to the admission records.

Costs include constructing a fresh engine for each integrated call. The data generator, independent verification pass and output comparisons run outside the measured interval. Reported evidence can expose disagreements and costs on these particular generated inputs. It does not establish general application correctness or estimate how often the two workload profiles occur in practice.

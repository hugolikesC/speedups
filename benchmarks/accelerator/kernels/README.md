# Compare online Python batch kernels

This experiment ranks alternate implementations of a generic batch loop. Each entry is an independent Python file with `make(score, post, initial, k, capacity)` and an engine method `apply(items, changes)`. The [plan](PLAN.md) specifies semantics, eligibility, the exact shortlist rule and limitations. Read the [two controls](engines.py), [development generator](development.py), [confirmation design](confirmation.py) and [audit](audit.py) to see what is actually exercised.

Use the standard library from this directory. The smoke test supports Python 3.10+ and only creates temporary stand-ins and fake counter readings. It includes a deliberately over-budget kernel, invalid values, a broken import, an excluded entry, absent slots, corrupted evidence, fresh-engine checks, joins and replay. It does not inspect any real entry.

```sh
python3 -I -B -S check.py
```

## Results

The [screen](DEVELOPMENT.md) selected six entries from 99. On the [fresh comparison](RESULTS.md), the initial leader BD fell behind the faster control. AX, which [delays building an index](entries/AX/README.md), had the highest lower geometric mean across the two Python versions. It won 40 and lost 40 of the paired comparisons. Its worst median was 2.61 times the faster control's time. The narrow mean advantage on one build does not establish a general improvement.

## Check existing evidence

With all seven JSON files and the same source tree, verify the source manifest, canonical JSON digests, panel input and complete oracle output digests, schedules, recorded durations, batch joins and exact choice. The verifier regenerates the inputs and oracle, without executing any submitted kernel. A local digest can detect changes relative to a trusted lock. It cannot prove how a duration was obtained.

```sh
python3 -I -B -S driver.py --verify dev313.json dev315.json confirm313.json confirm315.json
python3 -I -B -S tables.py --development --check DEVELOPMENT.md
python3 -I -B -S tables.py --check RESULTS.md
```

Replay runs the submitted code, including each warm-up and six measured passes with the clocks disabled. Use the corresponding interpreter for each record. Admission runs on 3.13. A changed failure on another runtime may prevent an exact replay. Review arbitrary Python before running it. This harness provides no sandbox.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --replay dev313.json confirm313.json
python3.15 -B -S driver.py --replay dev315.json confirm315.json
```

## Reproduce a study

Start with a fresh copy containing the sources and trusted `entries/A/kernel.py` through `entries/CU/kernel.py` as available. Leave records from other runs in their original directory. Use the same host for both interpreters, regular GIL CPython on arm64 macOS. Run serially with a quiet machine. Set the hash seed in the environment for the entire run. The measurement command intentionally requires environment variables to be active.

```sh
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --freeze
python3.13 -B -S driver.py --check
```

Add any predeclared `--reject 'CODE=public reason'` to `--freeze`. Each optional `--entries PATH` override needs to point to the same set of files for every subsequent command, including reports. SHA-256 pinning covers the scripts, plan and kernel files. Freeze only hashes the entries. Admission writes a durable status for every slot. If trusted code later fails an answer check or raises a regular exception, remaining entries still run and the report lists the defect.

Run both development builds, either in one pass each or in contiguous parts. The following POSIX shell example uses nine parts of eleven slots. The files for each part can be verified separately. Joining recomputes and records each component digest and requires exactly one copy of every part.

```sh
set -e
for v in 3.13 3.15
do
  tag=$(printf "%s" "$v" | tr -d .)
  for i in 1 2 3 4 5 6 7 8 9
  do
    "python$v" -B -S driver.py --measure dev --batch "$i/9" --out "part$tag-$i.json"
  done
  "python$v" -B -S driver.py --join part"$tag"-*.json --out "dev$tag.json"
done
python3.13 -B -S driver.py --select
python3.13 -B -S tables.py --development > DEVELOPMENT.md
```

For one pass per build omit `--batch` and name each output directly `dev313.json` or `dev315.json`. Keep the same partition on both builds. Publish or otherwise lock `sources.json`, `admission.json`, both complete development files and `selection.json` before confirmation. The development result files determine the new seeds, so a new screen also generates a different confirmation set. To reproduce the same confirmation inputs in a separate directory, copy those five original files and the frozen sources.

```sh
python3.13 -B -S driver.py --measure confirm --out confirm313.json
python3.15 -B -S driver.py --measure confirm --out confirm315.json
python3.13 -B -S tables.py > RESULTS.md
```

The drivers recheck source hashes and require new timing filenames. Canonical paths make phase relationships explicit. A study with no complete candidate stops before selection. A wholly failed confirmation produces a failure report. Failures in the controls, file integrity or harness abort the run.

## Reading the records

The JSON envelope has `record` and its canonical SHA-256. The runtime, entry sequence, job load, complete expected-output digest and source, admission and selection links are in the record. For each successful job, `order` gives the method digits in execution order, with 0 Direct, 1 Bounded and 2 the candidate. Each matching `ns` row stores three pairs `[full, first]` in that order. Row zero is the warm-up. Full includes setup and synchronous release with all replies live. First includes setup and the first complete answer. Raw times can be inspected without accepting an aggregate score.

For all 99 qualifying entries, development gives 22,999,680 input positions per build across candidate prechecks, warm-ups and scored passes. Confirmation with six finalists uses 9,017,184. Add admission, independent oracle construction, per-process control checks, small contract probes and verification. These counts set the scale, with no bound on runtime for arbitrary submissions.

# One decision for a family of online requests

These three studies ask whether one implementation chosen on known
examples still helps across independently written applications. Each
engine sees a specification once, then one request at a time. It returns
a complete immutable answer before seeing the next request. One fixed
choice per study must serve all new streams and both runtimes.

| Study | Request | Eligible engines | Analysis, validator, audit, controls | Application sources |
|---|---|---|---|---|
| sets | Update scores and return the ordered top k | AN–AR | AS, AT, AU, AV | AW–BG |
| runs | Apply counted state transitions and add costs | BH–BL | BM, BN, BO, BP | BQ–CA |
| lookups | Find a range minimum and its first index | CB–CF | CG, CH, CI, CJ | CK–CU |

The study folders contain the individual plans. Run these commands from
`benchmarks` in a trusted checkout with ordinary GIL-enabled CPython.
Use 3.13 and 3.15 for recording and 3.10+ for the mock checks. Set the
two interpreter commands to match your local installations.

```sh
study=sets
py13=python3.13
py15=python3.15
export PYTHONHASHSEED=280173
python3 -B test_bulk.py
"$py13" -B bulk_trials.py "$study" --audit
```

## Replaying saved files

```sh
"$py13" -B bulk_trials.py "$study" --verify "$study"/development-*.json "$study"/test-*.json
"$py13" -B bulk_trials.py "$study" --replay "$study"/development-313.json "$study"/test-313.json
"$py15" -B bulk_trials.py "$study" --replay "$study"/development-315.json "$study"/test-315.json
"$py13" -B bulk_trials.py "$study" --report
```

Verification regenerates samples, analysis and reference answers, and
checks source identities, input and reference digests, stream sequence,
the locked selection, round order and clock fields. Replay also exercises
every method without a clock. The report verifies all four standard
files first. Verification runs Python code from this checkout. A checksum
detects accidental changes but cannot establish provenance or prove
that recorded durations were observed.

## Running a new trial

Use a separate clean copy of the sources without generated JSON records.
The commands refuse to overwrite existing files. Choose `runs` or
`lookups` in place of `sets` for the other studies. Run one recording
process at a time. Avoid `-I`, `-E` and `-O` for measurement.

```sh
"$py13" -B bulk_trials.py "$study" --check development
"$py13" -B bulk_trials.py "$study" --freeze
"$py13" -B bulk_trials.py "$study" --measure development --out "$study/development-313.json"
"$py15" -B bulk_trials.py "$study" --measure development --out "$study/development-315.json"
"$py13" -B bulk_trials.py "$study" --choose "$study/development-313.json" --out "$study/choice.json"
```

To keep application code separate until selection, replace the freeze
line with `--freeze --held-directory PATH` after the study name. The
directory must contain each application's `LETTER/workload.py`.
Freezing reads bytes for hashes without importing those files. Only
relative filenames and SHA-256 hashes go into `sources.json`. With no
override, the files come from the study folder. Development never needs
the held files after freezing. Publish the choice before making the
matching workload files available under the study directory. The driver
checks the choice and identities locally. It cannot enforce publication
chronology. A rerun of published inputs is a reproduction.

```sh
"$py13" -B bulk_trials.py "$study" --check test
"$py13" -B bulk_trials.py "$study" --measure test --out "$study/test-313.json"
"$py15" -B bulk_trials.py "$study" --measure test --out "$study/test-315.json"
"$py13" -B bulk_trials.py "$study" --report
```

## Rules and interpretation

* Development uses six streams on each of seeds 346121 and 680213.
  Test uses eleven applications on each of seeds 796553 and 503111.
  Seeds of the same application share code. Every stream runs Whole,
  Basic, five competing engines and Control. Control repeats Whole on
  development and uses the application's own specialist on test.
* Generate inputs, check workload budgets and compute independent answers
  outside the clocks. Check exact built-in types and ASCII representations
  of all replies after engine release. Untimed checks also test each answer
  immediately. Retain the replies throughout each pass. Construction
  receives only the specification.
* Use one warmup pass per method, then eight measured rounds. Within those
  rounds every method occupies each position once and each directed pair
  occurs once as adjacent methods. Collect generation zero before starting
  each clock. Store raw pairs of full and first-reply nanoseconds, keeping
  warmup pairs separate. Full time includes creation, all requests, the
  first checkpoint and engine release. First-reply time includes creation
  through the first complete reply. Imports, generation, verification and
  final reply disposal are excluded.
* For each method and stream add the fourth and fifth smallest full costs
  of eight. This is twice the median. Multiply the 12 integers on CPython
  3.13 development. Take the smallest product among the five eligible
  engines, breaking exact ties alphabetically. The common power of two
  cancels. The rule gives equal weight to proportional changes per stream.
* The report gives group sums, ratios of sums, geometric means of paired
  ratios, extrema and strict wins, ties and losses. Each loss identifies
  all faster alternatives. The two clocks can favor different choices.
  A family result does not imply a gain on an arbitrary future request.

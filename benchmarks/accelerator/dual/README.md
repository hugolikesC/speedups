# Portable two-stage strategies

A direct nested map processes every record. A dictionary can skip the second step on a repeated intermediate value. A more general function has to recognize which values can share results and must preserve exception order. This [experiment](PLAN.md) compares 99 approaches to making that decision inside one batch. The applications come from [the earlier study](../stages/README.md). Selection uses 27 applications and the confirmation set uses the other 72.

## Inspect the experiment

- [Method sources](entries/) include an explanation and a small check for each candidate. All 99 author checks ran on CPython 3.10, 3.13 and 3.15 before registration. They do not decide qualification.
- [Code reviews](reviews.json) record one inspection per implementation. Reviewer `i` reviewed candidate `(i + 37) % 99` in spreadsheet order, starting at zero. Reviewers and submitters are AI agents. Their assessments may miss bugs and are distinct from the executable qualification checks. Each review includes the exact hash of the code it covers.
- [Probe descriptions](PROBES.md) explain the 34 examples and failure codes. [Admission](admission.py) also checks syntax, imports and declaration rules. Run reviewed code only. Those checks do not provide a sandbox.
- [Source registration](sources.json) pins the code, the application registry, review data and [original portable implementation](frozen/first.py). Separate records bind the exact inputs, computed intermediate tuples, reference replies, orders and selected methods. The registrations help reveal changes to this trusted checkout. They do not authenticate performance or prove general correctness.

## Verify the archive

From this folder use standard Python 3.10 or later. The first two commands test synthetic sources, faulty strategies, selection, fabricated records and replay with artificial counters. The next commands apply once both phases have been published. Verification checks the submitted sources as data without invoking them.

~~~sh
python3 -I -B -S -bb check_probes.py
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --verify probes313.json probes315.json dev313.json dev315.json confirm313.json confirm315.json
python3 -I -B -S tables.py --development --check DEVELOPMENT.md
python3 -I -B -S tables.py --check RESULTS.md
~~~

To see individual times, run `python3 -I -B -S tables.py --jobs SLOT` for a confirmed finalist, or add `--development` for an admitted method in development. Each row gives integer nanoseconds to the complete tuple. Control order in the table is constant. Execution order is independent of performance and is recorded in each raw row.

Replay executes trusted applications and entries. It compares actual answers with freshly generated references and preserves failure categories. No clock is read by the study. Use the corresponding regular arm64 Mac interpreters with their environment enabled.

~~~sh
export PYTHONHASHSEED=804731
python3.13 -B -S -bb driver.py --replay probes313.json dev313.json confirm313.json
python3.15 -B -S -bb driver.py --replay probes315.json dev315.json confirm315.json
~~~

## Create new records

Work on a copy. Keep the entire sibling `stages` tree. Start with no generated JSON files in this folder except `reviews.json`. That file belongs to the inputs. The freeze step checks the review assignment and code hashes. Run all measurements sequentially with no concurrent benchmarks. Do not use `-I` or `-E` when the fixed hash seed is required.

~~~sh
python3 -I -B -S driver.py --freeze
export PYTHONHASHSEED=804731
python3.13 -B -S -bb driver.py --probe --out probes313.json
python3.15 -B -S -bb driver.py --probe --out probes315.json
python3 -I -B -S driver.py --register dev
python3.13 -B -S -bb driver.py --measure dev --out dev313.json
python3.15 -B -S -bb driver.py --measure dev --out dev315.json
python3 -I -B -S driver.py --select
python3 -I -B -S tables.py --development --out DEVELOPMENT.md
python3 -I -B -S driver.py --register confirm
python3.13 -B -S -bb driver.py --measure confirm --out confirm313.json
python3.15 -B -S -bb driver.py --measure confirm --out confirm315.json
python3 -I -B -S tables.py --out RESULTS.md
~~~

The source and job locks precede each set of timing calls. The second stage uses the first five qualifying methods in the frozen development ranking. A rejected first pick leaves the primary confirmation result unavailable. A favorable result on this family of synthetic applications does not establish performance on a new deployment.

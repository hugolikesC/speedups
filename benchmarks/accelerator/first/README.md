# A first call without calibration

Start with the [plan](PLAN.md), [input contract](CONTRACT.md) and [original application suite](../README.md). Each algorithm receives an independent job. It must decide what work to do and return the complete answer in one call. A one-frame input and a whole history are different experiments. The primary result follows the first development choice on single frames from 75 other applications.

A time ratio above one favors the submitted method. Direct recomputes each position. Generic takes the fastest of three general controls for that job. Best also considers the application's own specialist. These last two baselines benefit from knowing each outcome. Inspect the number of wins and the largest loss as well as the totals.

## Check the evidence

Use a trusted source tree and Python 3.10 or later from `benchmarks/accelerator/first/`. Keep the adjacent original applications, `sources.json` and `eligibility.json` in their original locations. All commands use the standard library. The tests use synthetic entries and artificial clocks.

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --verify dev313.json dev315.json confirm313.json confirm315.json
python3 -I -B -S tables.py --development --check DEVELOPMENT.md
python3 -I -B -S tables.py --check RESULTS.md
~~~

Verification checks the recorded sources, registered job descriptions and fingerprints, phase and build, probe outcomes, exact order, duration format and failure classifications. Checking confirmation recomputes the selection from the two development files. The report commands compare both builds and regenerate the tables. These checks do not import the submitted entries. To show every paired job for a qualifying entry, use `tables.py --jobs CODE` with the actual candidate code. Add `--development` for the screen.

Replay executes the trusted functions, regenerates each input, recomputes every answer and checks the outcomes of all scheduled calls. It uses the order in the recorded build and takes no new timings. Use the original Python versions to investigate any version-sensitive behavior.

~~~sh
python3.13 -I -B -S driver.py --replay dev313.json confirm313.json
python3.15 -I -B -S driver.py --replay dev315.json confirm315.json
~~~

## Create new recordings

Use a copy with empty recording paths in this directory. Files are created exclusively. Keep the original application inputs and sibling source locks. Review candidate source before execution. To decline an unsafe or inapplicable entry, append `--reject "CODE=reason"` to the freeze command. Missing and rejected slots remain visible. Only `candidate.py` runs in a contest call. The adjacent entry tests and explanations are outside the timing protocol.

~~~sh
python3 -I -B -S driver.py --freeze
python3 -I -B -S driver.py --register dev
~~~

Publish the source lock and development registration before timing. Use ordinary GIL CPython 3.13 and 3.15 on the same arm64 Mac, one process at a time. The measurement commands need environment settings, so omit `-I` and `-E`.

~~~sh
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --measure dev --out dev313.json
python3.15 -B -S driver.py --measure dev --out dev315.json
python3 -I -B -S driver.py --select
python3 -I -B -S tables.py --development > DEVELOPMENT.md
~~~

Publish the development records and `selection.json` before registering confirmation jobs. Publish their registration before the second pair of recordings. A new selection changes the generated seeds even when the same methods win because the decision includes the development record digests.

~~~sh
python3 -I -B -S driver.py --register confirm
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --measure confirm --out confirm313.json
python3.15 -B -S driver.py --measure confirm --out confirm315.json
python3 -I -B -S tables.py > RESULTS.md
~~~

## How to read a recording

`devjobs.json` and `confirmjobs.json` list the ordered inputs. Each measurement record repeats those descriptions. Job IDs index `record.results` from zero. Each `ns` array follows the names in that job's `order`. A positive number is one duration in nanoseconds. A string identifies an import, binding, callback, mutation or result failure. A duplicate input refers back to an earlier row and has no additional calls. Probe failures remove a candidate before scheduling. A later failure disqualifies that candidate for both builds of the stage. A control failure drops the job for everyone. Inspect these records before drawing conclusions.

The measurement process starts each invocation with fresh module namespaces and code objects recreated from trusted local compilation. Definitions, imports and generation-zero collection happen before starting its clock. The same interpreter and library modules serve many different inputs. The records cannot establish timing accuracy, hardware independence or the absence of hidden preparation in arbitrary code.

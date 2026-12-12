# Complete JSON after updates

If a caller already knows which record changed, it can avoid encoding every
payload from scratch. Each reply is still a complete sorted ASCII document
with a final line feed. All tests compare the entire byte sequence.

| Input already available | What to try | What to measure |
|---|---|---|
| Full versioned record map | [SnapshotEncoder](../../docs/snapshots.md) | [Packaged and direct costs](transfer/RESULTS.md) |
| A complete feed of insertions, edits and removals | [Research candidate C](edits/C/README.md) | [Edit feed results](edits/RESULTS.md) |
| Full dictionaries without IDs | [Stable layout](transfer/measure.py) or a direct encoder | [Cost of identifying changed versions](transfer/RESULTS.md) |
| Fixed fields, each a string, integer or null | [FixedRows](../../docs/fixed.md) | [Matched application comparison](../pipeline/RESULTS.md) |

## What the experiments show

The [short report](SUMMARY.md) explains the initial selection and the
stronger follow-up. The original [design](PLAN.md) locked algorithms before
opening development data and [chose F](CHOICE.md) before opening test data.
The [results](RESULTS.md) include every stream and every candidate.
The [research implementation](F/README.md) can use CPython's internal
JSON encoder with cycle detection disabled. The package keeps normal
cycle checks. The [order sensitivity checks](verification/README.md)
include a corrected performance bug and the cases where its repair costs
more. The [edit study](edits/PLAN.md) uses previously seen workloads.

## Reproduce from this directory

Use standard-library Python 3.10 or later. The original clocks are from
CPython 3.13, 3.15 and 3.10 on one machine. These commands require no
network or Git repository.

~~~sh
python3 -B compare.py --audit
python3 -B tables.py
python3 -B compare.py --replay test
python3 -B transfer/tables.py
python3 -B verification/check.py
python3 -B edits/tables.py
~~~

Choose new paths to preserve the recordings. The final command requires
the pinned public commit windows in local Git repositories. The project
directory contains separate repositories named requests, flask and
pytest. The local speedups checkout needs the recorded earlier history.

~~~sh
export PYTHONHASHSEED=280173
python3 -B compare.py --measure test --out new-test.json
python3 -B compare.py --verify new-test.json
python3 -B edits/trial.py --measure test --out new-edits.json
python3 -B transfer/measure.py --generated --out new-generated.json
python3 -B transfer/measure.py --projects "$projects" --local ../.. --out new-projects.json
~~~

The [Git conversion](records/README.md) encodes raw paths as hexadecimal
and uses blob IDs within each job. It checks the complete output against
the earlier [live worker](../../labs/history/live/README.md). Parsing can
vary with the interpreter. Use CPython 3.13 for this reproduction.

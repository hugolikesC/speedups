# Full replies from changing programs

The [short report](SUMMARY.md) explains why optimizing the output routine
helped more consistently than changing how the program computed its values.
Each application supplies complete input edits. Every method returns a
complete compact ASCII JSON array with one LF. Old replies remain valid.
These are generated application streams. No timings include transmission or
generating the data.

## Evidence in order

| Question | Read | Reproduce |
|---|---|---|
| Does the original combined method beat the application? | [Plan](PLAN.md) and [measurements](RESULTS.md#original-application-comparison) | [Trial](trial.py) |
| Does the direct program pay extra costs? | [Changing a single encoder flag](cycles/README.md) | [Cycle checks](cycles/cycle.py) |
| Which part accounts for the gain? | [Matched design](matched/PLAN.md) and [measurements](RESULTS.md#matched-follow-up) | [Extract raw calculators](matched/export.py) and [run them](matched/measure.py) |
| Do the published interfaces work as well? | [Package results](package/RESULTS.md) | [Validation checks](package/README.md) |
| Does native code help once calculations are included? | [Application and dashboard comparison](accelerated/TRANSFER.md) | [Optional build](accelerated/native/README.md) |
| Can the same writer beat a specialist on new data? | [Independent comparison design](accelerated/PLAN.md) | [Trial](accelerated/compare.py) |

The package supports two independent ways to apply these results. Start
with [FixedRows](../../docs/fixed.md) if labels are fixed and all values are
scalar. Try [Graph](../../docs/graph.md) if dependencies are fixed and
changes affect small parts of the calculation. The two approaches can be
combined or used separately.

## What a result means

The first-response column is the interval through the first complete
reply and includes initialization. The full-stream column includes that
first reply. Adding the two counts it twice. One excluded warm pass is
recorded before the eight measured rounds. Every cell is derived from
saved nanoseconds. Program and oracle checks occur outside those timers.

The matched follow-up uses [reviewable source adapters](matched/ports.py)
for each hand-written implementation. They keep the calculations, omit
the final sorting and formatting, and return the original target order.
For the two applications that traversed labels in a different order, the
adapter instead visits positions in target order. A separate variant
changes only cycle detection where the original used the JSON default.
Raw tuples have type and value checks before any timing is accepted.

## Recheck without network access

Run from this directory with CPython 3.10 or newer. Standard checks need
no compiler. The final command validates timing files and reference
outputs for the native follow-up without loading a binary.

~~~sh
python3 -B writers.py
python3 -B verification/check.py
python3 -B matched/export.py
python3 -B tables.py --replay
python3 -B package/tables.py
python3 -B accelerated/tables.py --transfer
~~~

To collect fresh timings use unused paths and a quiet machine.

~~~sh
export PYTHONHASHSEED=280173
python3 -B trial.py --out new.json
python3 -B trial.py --verify new.json
python3 -B matched/measure.py --out new-match.json
python3 -B matched/measure.py --verify new-match.json
python3 -B package/compare.py --out new-package.json
python3 -B package/compare.py --verify new-package.json
~~~

The [plan for fresh scalar scenarios](accelerated/PLAN.md) distinguishes
new writers from comparisons on these previously studied applications.

# One engine for three online tasks

This comparison runs the same interval engine with a fixed adapter
for each of [sets](../sets/PLAN.md), [runs](../runs/PLAN.md) and
[lookups](../lookups/PLAN.md). Each call receives one request, without
access to later requests. The [plan](PLAN.md) specifies the timing,
balanced order and interpretation. There is no second selection step.

Use a trusted checkout. Run these commands in `benchmarks/intervals`.
Everything uses the standard library. Set the interpreter names to your
local regular CPython installations.

## Check the framework or replay saved records

```sh
py13=python3.13
py15=python3.15
export PYTHONHASHSEED=280173
python3 -B check.py
"$py13" -B compare.py --verify development-313.json development-315.json test-313.json test-315.json
"$py13" -B compare.py --replay development-313.json test-313.json
"$py15" -B compare.py --replay development-315.json test-315.json
"$py13" -B compare.py --report
```

`check.py` uses temporary mock programs and artificial clock readings.
It needs Python 3.10+ and the shared benchmark scripts. Verification
checks the hashes and regenerates prior evidence. It executes the
trusted input generators, analysis and reference validators. Replay
also reruns all four methods once, checking both immediate and retained
answers. The report verifies the four standard records and prints
Markdown. None of these commands remeasures the saved durations.

## Run a new comparison

Use a clean copy without generated records in this directory. Keep the
original family records under their respective directories. New files
are created exclusively. Before opening transfer applications, run

```sh
"$py13" -B compare.py --audit
"$py13" -B compare.py --check development
"$py13" -B compare.py --freeze
```

The audit exercises the generic adapters independently. The development
check compares Generic, Direct and Basic with the reference on all 36
streams. Neither operation requires prior choices. Freeze creates
`sources.json` without importing methods or applications.

Recording requires the corresponding [family records](../BULK.md),
the original source manifests and choice files, including
`development-313.json` for all three families. The test commands also
require the matching application sources. Use one process at a time
with environment variables enabled and optimization flags off.

```sh
"$py13" -B compare.py --measure development --out development-313.json
"$py15" -B compare.py --measure development --out development-315.json
"$py13" -B compare.py --check test
"$py13" -B compare.py --measure test --out test-313.json
"$py15" -B compare.py --measure test --out test-315.json
"$py13" -B compare.py --report
```

The untimed test check uses the 3.13 reference records. A measurement
uses the matching runtime's references and the same fixed 3.13 choices.
Only the new complete timings contribute to the main comparison.
First-reply costs are shown separately. Retain all losses when sharing
the tables. A successful replay checks consistency with the local
sources and answers. It cannot authenticate how a file was produced.

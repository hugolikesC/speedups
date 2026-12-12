# Fresh-process cost of nested queries

A small supplier basket makes it possible to check the entire output of a
short job and a long-running stream. The [plan](PLAN.md) specifies the
prices, discounts, update order, questions and timing boundary. The four
methods produce byte-identical ordered tuples.

## Run from the repository root

Use an ordinary GIL-enabled CPython on macOS or Linux. The automatic
check builds the package extension in a temporary folder, launches 16
untimed processes and prints the length and SHA-256 of each expected
answer stream. An existing trusted binary can be passed with `--binary`
to skip the build. Rebuild for each interpreter.

```sh
study=benchmarks/requests/native/startup
python3 -I -B -S "$study/driver.py" --check
directory=$(mktemp -d)
binary=$(python3 -B -m speedups.fastqueries "$directory")
python3 -I -B -S "$study/driver.py" --measure trial.json --binary "$binary"
python3 -I -B -S "$study/driver.py" --verify trial.json
python3 -I -B -S "$study/driver.py" --report trial.json
```

`--measure` requires a new output filename. Load only a trusted library
built from the same package. The driver stages a fresh copy for each
native process. The package is loaded by explicit path through
`speedups.fastqueries.load`. A checkout with matching sources can be
specified via `--checkout DIR`.

## Reading the numbers

Each recorded duration starts before spawning a child and ends after
capturing its outputs and waiting for exit. It includes imports, preparing
the initial data, creating the engine, generating every update, computing
answers and writing all bytes. The parent verifies every byte outside the
clock. Compiling, staging the temporary files and removing them are
excluded. The file cache can be warm. The results measure complete job
latency, including a fresh interpreter. They do not isolate import time
or represent the per-update throughput of an already running service.

The hand-written `plain` method uses no package and calculates the basket
from scratch on each update. A domain-specific service could also maintain
subtotals directly. Both Python package modes and the checked native
engine run the same opaque Python function. The `trusted` mode assumes
valid calls. The native version includes the public loader's own Python
imports and initialization. A checked/native ratio above one means a
shorter median time for the native method.

The four lengths are prefixes of one deterministic workload, with 98,
792, 12,714 and 203,454 output bytes respectively. Half the edits affect
unselected prices. Each section has shared queries, and the total appears
twice in every reply. Results need not transfer to other edit patterns,
a different calculation, a larger data set or a different machine.

## Record checks

Each case has an excluded `warm` row and eight `rounds`. Entries in
execution order are `[method, ns, bytes, sha256]`. Durations are positive
integer nanoseconds. `--verify` and `--report` use no compiler, extension
or Git history. They require the frozen study files, check the schedule
and source fingerprints, and independently regenerate the expected
complete-output hashes. `verify(data)` offers the same core validation
for a parsed JSON object.

For offline verification, `--checkout DIR` additionally checks the
package source hashes and `--binary PATH` checks the recorded artifact
name, size and digest without loading it. Without these optional inputs
the package and artifact fingerprints serve as provenance fields. A
record check cannot independently attest to the clock or the origin of
the binary.

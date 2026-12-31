# Does skipping update steps still pay from process launch?

[In-memory measurements](RESULTS.md) · [Worker](step_once.py) · [Trial script](launch.py) · [API](../../../docs/periodic.md)

The earlier tests measured the cost of one calculation on prepared tuples. Here the subject is the public version 0.25.0 portable Python wheel built from [this source](https://github.com/hugolikesC/speedups/tree/d91b249cee028f8093a83f58e0a5f096fd9972ec). The workload families have already been seen. Change the seeds and add a two-million-step horizon to test how much work is needed before the saving covers Python startup.

Each child process loads the same workload module, reads the prepared JSON, builds immutable tuple inputs and emits the final state in compact JSON followed by a newline. Every output must match an independent matrix calculation exactly.

* A imports the installed package and calls `Accelerator().advance` with normal shape and growth checks.
* M uses the same installed package with the dense matrix calculation selected by `strategy="direct"`.
* D runs the workload author’s literal update loop. It needs no package import and runs through two million updates.
* X imports a specialist written for that application. It is available on the familiar group only.

The clock starts immediately before subprocess launch and ends after output capture and exit. Imports, parsing, validation inside each method, planning, updates and serialization are included. Generating the inputs, installing the wheel and comparing the replies are excluded. The operating system may retain file pages and the installation may have bytecode. Each child handles one job with no saved plan.

## Decision rule

Use 24 familiar and 24 previously reserved workloads. For each, use the same starting state and schedule at 12, 200,000, 2,000,000 and 10¹⁵ ticks. Collect five fresh processes per method and job with shuffled blocks on CPython 3.13. Reverse all job and block orders and change to CPython 3.15 for the second pass. This gives 6,240 fresh processes.

In the previously reserved group, compare A with D at each measured horizon. Report a consistent twofold gain for a horizon only with a ratio of sums of medians of at least two in both passes, with no individual loss above 10%. Apply the same rule separately to M and the familiar X controls. Keep the groups and horizons separate. No speed comparison against D at a quadrillion ticks is possible from these records. These workloads are synthetic and this is a whole-command replication on related inputs.

## Reproduction

From a trusted checkout in this folder, set `wheel` to the absolute path of the verified 0.25.0 portable wheel. Run

```sh
out=$(mktemp -d)
python3.13 -m venv "$out/one"
python3.15 -m venv "$out/two"
"$out/one/bin/python" -m pip install --no-index --no-deps "$wheel"
"$out/two/bin/python" -m pip install --no-index --no-deps "$wheel"
python3.13 -IBS -bb launch.py 1 "$out/one/bin/python" "$out/a.jsonl"
python3.15 -IBS -bb launch.py 2 "$out/two/bin/python" "$out/b.jsonl"
```

Use new output paths. The results include the Python versions, platform and hashes of the installed sources. A reproduction may take several minutes.

## Check the recorded runs

The [original design](https://github.com/hugolikesC/speedups/blob/6f3c8aed43bd639adc365b25c8f6bc03665cfa45/benchmarks/accelerator/periodic/COMMANDS.md) preceded both passes. The [report](LAUNCH.md) includes the results. From this directory, use the following commands to validate the recorded timing structure, reconstruct the inputs and regenerate the Markdown.

```sh
python3 -IBS -bb audit_launch.py verify --inputs
python3 -IBS -bb audit_launch.py report
```

# Can nested range sums pay for an entire new process?

The [arithmetic screen](CHOICES.md) used immutable tuples as input. The new experiment uses the public [0.26.0 interface](../../../docs/range-sums.md), one process per answer. This is a transfer study on 24 formula strings. These examples are independent of the solver ranking. We have already checked some of their outputs while testing the new interface.

## What goes into the clock

Use one Apple Silicon Mac. Start immediately before the parent creates a subprocess and stop after capturing the output and the exit status. Each child imports the problem definition, reads one local JSON parameter file, calculates one integer and prints a newline after the answer. The public paths include importing the accelerator, parsing text, checking the domain and planning. Every process starts with no saved solver state. Executable, library and file pages and installed bytecode may be warm. Setting up the environment, preparing the problem and checking the reply are outside the timer.

* A calls the normal installed range solver.
* M calls the same interface with its independent rational calculation.
* D uses the generator expression written out as Python code in the example.
* X uses a handwritten specialist for this exact example.

## Inputs and decisions

Each of 24 examples runs at four scales. Use n = 4 for short examples. Since two, three or four loops can visit very different numbers of positions at the same outer size, find the first n with at least 25,000 positions and then the first with at least 2,500,000. Count terms using exact symbolic sums of one over the actual domain. Check each threshold on both sides. For the final group use a trillion as the outer size.

Omit D only at a trillion. On every job compare all answers with a rational calculation and an independent problem-specific shortcut. Include five fresh launches per command, one in each shuffled block. Reverse both job and within-job order in pass two and change CPython 3.13 to 3.15. This gives 3,600 launches across two passes.

Use per-job medians and compare their sums separately at each scale with each rival. Report all losses. Call a gain consistent at a scale only if the rival takes at least twice as long in both passes and no individual comparison puts A more than 10% behind. The number of terms at one trillion describes the problem size. It cannot establish a speed ratio against an unmeasured loop.

[Controller](launch.py) · [Child process](range_once.py)

## Replay and audit

The [design before timing](https://github.com/hugolikesC/speedups/blob/80b58880a8afc1d8bd3becfcee13fbbf37aad0de/benchmarks/accelerator/range-sums/COMMANDS.md) and [recorded results](LAUNCH.md) preserve both sides of the experiment. From this directory, use a trusted checkout with the [portable 0.26.0 wheel](https://github.com/hugolikesC/speedups/releases/download/v0.26.0/speedups_lab-0.26.0-py3-none-any.whl) installed in two isolated environments. Set PY313 and PY315 to the environment interpreters. Only the first two commands are needed to audit the data without new timings.

```sh
python3 -IBS -bb audit_launch.py verify --inputs
python3 -IBS -bb audit_launch.py report
out=$(mktemp -d)
python3.13 -IBS -bb launch.py 1 "$PY313" "$out/pass-1.jsonl"
python3.15 -IBS -bb launch.py 2 "$PY315" "$out/pass-2.jsonl"
```

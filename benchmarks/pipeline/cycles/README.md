# Cost of checking scalar rows for JSON cycles

The original application trial compares complete programs. In eight of
the eleven hand-written programs, the standard JSON encoder checks for
cyclic containers by default. The generic writer in `writers.py` binds
its encoder with that check disabled. Here, each direct reply is a
fresh list of pairs of scalar values. Such a reply cannot contain a cycle.

This is a **post hoc sensitivity check** on applications J through Q.
I and S already disable cycle checks. R uses an integer format string.
The local [script](cycle.py) loads two in-memory copies of each of the
eight original direct programs. The sole source change in the second
copy adds `check_circular=False` to the JSON encoder constructor. The
published source files are untouched.

## Reproduce

Use Python 3.13 or 3.15, a trusted copy of the pipeline trial and the
standard library. Run here, replacing the first line with a local path.

```sh
root=/path/to/speedups/benchmarks/pipeline
PYTHONHASHSEED=280173 python3 -B cycle.py --measure "$root" > my-run.json
python3 -B cycle.py --report py313-cycle.json py315-cycle.json my-run.json
```

The script checks the app sources against the original recording,
regenerates both seeds, runs the independent graph oracle and checks
its output digest. Both variants use the published `trial.timed` hand
path. Every run includes construction, both initial and later replies,
retention of all outputs and release of the engine. Inputs, module
loading and oracle checks lie outside that clock. After every run the
script verifies all output bytes and the input fingerprint.

One warmup for each variant is discarded. Each variant goes first in
four of the eight recorded pairs per stream. The raw records contain the
order and [first response, complete stream] durations in nanoseconds.
The table sums the 16 per-stream medians of complete-stream costs.

| CPython | Original | Cycle checks off | Original / off | Streams favoring off |
|---|---:|---:|---:|---:|
| 3.13.18 | 95.479 ms | 82.856 ms | 1.152 | 16/16 |
| 3.15.3 | 88.690 ms | 77.016 ms | 1.152 | 16/16 |

This check isolates one source of extra work in those direct programs.
Treat these as separate runs. Do not splice them into the original
timings or derive a head-to-head graph ratio from different runs.
Comparing both calculation methods with the same two writers in one
balanced experiment would separate computation and formatting better.

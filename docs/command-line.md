# Try the accelerator from a terminal

Use Python 3.10 or newer in an environment where the current package is installed, or run these commands at the root of the source checkout. All commands use local data. Building the native extensions also needs regular GIL-enabled CPython, a C11 compiler and matching Python development headers on macOS or Linux.

## Get and check a first answer

~~~sh
python -m speedups first
~~~

This example normalizes 16,384 product labels, looks up inventory and ranks three positions. It checks the full answer against a direct calculation after the clock stops. A correct run returns `positions` equal to `[1, 5, 9]` and `training_jobs` equal to zero. The portable command requires no compiler or file setup.

If you installed the matching native wheel, try `python -m speedups first --bundled` from outside the source checkout. The switch explicitly loads the packaged extension. The command reports an error if it is missing. It never attempts to download or compile a replacement.

The JSON `total_ns` covers helper import and engine initialization (`setup_ns`), label normalization (`map_ns`), then lookup, job construction and ranking (`lookup_and_rank_ns`). It excludes interpreter launch, CLI parsing, importing the accelerator class, making the inputs, the independent check and printing. This single local observation helps you see the work involved. For a paired performance comparison, use [the experiments](../benchmarks/accelerator/INDEX.md).

## Check a complete pipeline

~~~sh
python3 -m speedups demo
~~~

The scanner reads four order positions. A [byte transformation](tables.md) removes separators and folds product letters to uppercase. The [watched calculation](accelerator.md) then looks up stock, converts units to boxes, keeps the best two positions and [encodes a response](accelerated-output.md). The demo derives an [integer program](integer-output.md) from the same calculation. It checks that both programs emit identical bytes and that each ranking contains the expected positions.

| Event | Winning positions | First-stage calls in the watched calculation |
| --- | --- | ---: |
| First scan of ABCA | 0 and 3 | 3 |
| Raise stock for C from 6 to 16 | 2 and 0 | 1 |
| Repeat the request | 2 and 0 | 0 |

Positions start at zero. The two orders for A share a calculation but keep distinct positions. Independent verification runs for every frame and its extra calls are excluded from the counts. The output is JSON. Use `python3 -m speedups demo --native` to compile the optional extensions into a temporary directory and repeat the same check.

## Choose a complete implementation

~~~sh
python3 -m speedups plan
python3 -m speedups plan --native
~~~

This example defines one watched calculation over 32 product IDs. The [stream planner](streams.md) creates four ways to execute the same report. It can recompute each request, reuse work with the normal accelerator, specialize two integer stages or build a complete lookup table. The example explicitly declares that all 32 IDs are valid and that both stages produce integers.

Four training reports supply short and long examples. The planner saves its choices in memory and restores them, then checks both versions against the entire direct JSON response on two new reports. The output includes calibration time in nanoseconds, the number of bytes in the profile, and the last reply for each new report. Positions start at zero. The two answers are always `0, 10` and `15, 47`. The chosen methods can vary. Native compilation and loading finish before calibration. Use this example to try the interface. See [the timing guide](tuning.md) for comparing against an existing program.

## Compare an ordinary loop with local selection

~~~sh
python3 -m speedups compare
python3 -m speedups compare --json
~~~

A pure byte transformation competes with the same operation compiled into a translation table. The [selector](tuning.md) trains on four examples and then handles a short and a long block of other sizes. Both methods see the same data. The display gives median costs in microseconds from ten calls in alternating order. The JSON option uses nanoseconds. A ratio above one means that the selected call was faster. Dispatch is included and can slow a short job even when the selector chooses the original function.

Warm-up, checks and tuning take real time. The command reports that setup cost separately. For a rough break-even estimate with similar jobs, divide it by the time saved on each future job. A zero or negative saving never pays for setup. These short trials are a local illustration. Use your actual jobs before making a deployment choice.

## Build once for repeated use

~~~sh
python3 -m speedups build local-engines > engines.json
~~~

Choose a new or empty output directory. Keep the JSON outside it. The command prints absolute paths for loading these extensions with the same platform and interpreter. Only use local trusted sources, binaries and path files. A native extension executes code in your Python process.

~~~python
import json
from pathlib import Path
from speedups.accelerator import Accelerator

paths = json.loads(Path("engines.json").read_text(encoding="utf-8"))
engine = Accelerator.from_native(**paths, verify=True)
op = engine.integers(abs, lambda n: n * 2)
assert op.backend == "native"
assert op((-3, 7, -3)) == (6, 14, 6)
~~~

Rebuild when changing Python versions, operating systems or processor architectures. These optional binaries are outside the portable wheel.

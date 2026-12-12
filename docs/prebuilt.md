# Load an existing extension in a short job

For repeated command-line jobs, keep the prebuilt library at one stable path. Reuse that file with the same Python interpreter and platform. The helper imports just the components needed for loading a trusted native file. It accepts the same files as [fastqueries](fastqueries.md) and [fastrows](fastrows.md). [Fastobjects](fastobjects.md) already uses this loader.

## Build the files once

Use a trusted C11 toolchain and regular GIL-enabled CPython 3.10+ with its development headers. The directories must be new or empty. These commands print the two full paths. Capture them for the next step. Load only a trusted file, since loading a library executes its code.

```sh
queries=$(python3 -B -m speedups.fastqueries query-build)
rows=$(python3 -B -m speedups.fastrows row-build)
```

## Reuse the same files

```sh
python3 -B - "$queries" "$rows" <<'PY'
import sys
from speedups.prebuilt import load_queries, load_rows

make = load_queries(sys.argv[1])
encode = load_rows(sys.argv[2])(("total",)).encode
cart = make((150, 4), 1, lambda q, read, ask: read(0) * read(1))
for changes in ({}, {1: 6}, {0: 200}):
    sys.stdout.buffer.write(encode(cart.apply(changes, (0,))))
PY
```

The three totals are 600, 900 and 1,200. They are written in cents. The loader leaves the application module search path alone. It checks the platform and expected filename. It cannot establish that a library is trustworthy.

## What changed in the measurements

In the [fresh-process basket comparison](../benchmarks/requests/native/startup/load/RESULTS.md), a Python 3.13 worker with two updates took 75.320 ms loading a new copy through the original helper. Keeping the path stable lowered that to 46.766 ms. Using the smaller loader with the stable path brought it to 35.823 ms. A plain complete calculation took 35.629 ms. Startup alone can absorb all of a short job's savings.

On 4,096 updates the stable loader took 50.856 ms versus 96.180 ms for checked Python and 73.571 ms for trusted Python. For the same task on 3.15 it took 51.949 ms versus 87.090 and 59.227 ms. The fastest method on 3.15 was a direct import from an isolated directory containing one trusted file. Each timed worker included interpreter startup, imports, output and exit. Compilation and file preparation were separate. These results reflect one machine and one specific workload with potentially warm system caches. They cannot identify which system component is responsible for the cost of a new file.

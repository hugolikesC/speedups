# Compare JSONL exports on your snapshots

A queue monitor might publish a complete dashboard each time one worker
reports a change. This example measures how much it costs to turn each
snapshot into the same compact, name-sorted JSON line. It also checks
every output byte.

## Try it

With Python 3.10+ run this command from the repository root. It uses the
local package and 120 deterministic snapshots of 16 workers. Each worker
has a pending count, state and optional lag. The stream includes single
worker updates, full refreshes and quiet ticks.

```sh
python3 -B -m examples.rows.try_rows
```

With the package installed, you can run `python3 -B /path/to/try_rows.py`
from any directory. No compiler or extra Python dependencies are needed.

## Bring your own input

```sh
work=$(mktemp -d)
cat > "$work/queues.jsonl" <<'EOF'
{"waiting":4,"bay":"north","eta":null}
{"bay":"north","eta":12,"waiting":4}
EOF
python3 -B -m examples.rows.try_rows --input "$work/queues.jsonl" --output "$work/rows.jsonl"
```

The first output line is `[["bay","north"],["eta",null],["waiting",4]]`.
The input is one UTF-8 JSON object per line. The output is one ASCII array
of name/value pairs per line with exactly one final LF per snapshot.
`--output` is optional. It writes one extra verified pass using the native
writer if selected or `FixedRows` otherwise. The destination must be new.
The report shows measurements without printing input rows.

* Supply at least one object. Use exactly the same set of unique names
  on every line, in any order. Names sort by Python Unicode order before
  escaping. Empty objects are allowed. Blank lines and a BOM are rejected.
* Values must be strings, integers from −10¹⁸ to 10¹⁸ inclusive, or null.
  Booleans, arrays, nested objects, floats including exponent notation,
  non-finite numbers and duplicate keys are rejected.
* Choose a representative file that fits in memory. The script retains
  the prepared tuples, a reference export and a complete pass of results.
  It is a comparison tool for snapshots with fixed columns.

## Include the optional native writer

Pass a trusted prebuilt extension explicitly with `--library FILE`. To
build one yourself, use regular GIL-enabled CPython 3.10+ on macOS or
Linux, matching Python headers, a C11 compiler and an empty directory on
a filesystem supporting hard links. These commands use the bundled source
and the sample file created above. Omit `--input` for the built-in demo.

```sh
folder=$(mktemp -d)
library=$(python3 -B -m speedups.fastrows "$folder")
python3 -B -m examples.rows.try_rows --library "$library" --input "$work/queues.jsonl"
```

Keep the built file for later runs with the same interpreter and platform.
Loading a library executes native code. The demo never builds or searches
for one on its own.

## Read the results

Direct precomputes sorted positions and escaped labels, then renders every
value on every call. It relies on the validated input. Both package paths
use their checked `encode` methods. Each method must match an independent
compact `json.dumps` reference byte for byte, including its warmup.

Each pass creates a fresh writer or direct layout. Warmup includes setup
and encoding all rows. The next six passes per method balance position by
rotating through all method orders. Setup covers construction, and write
covers producing all complete replies in memory. Total measures both in
one pass. Setup, write and total each use their own median, so displayed
times may not add exactly. Direct divided by total above 1× favors the named writer.
Small samples and close results can vary between runs.

The script reports package imports, optional loading, input preparation
and the reference calculation separately. Interpreter startup, common
standard-library imports, the optional build, byte comparisons and final
file export are outside the measured passes.

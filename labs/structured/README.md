# Lossless JSON compaction and indexed table queries

This directory is a standalone Python 3.10+ package. It uses the standard library only. Store an ordered JSON value in a compact byte frame, read a few columns from a seekable file, or compute integer aggregates directly from encoded runs and progressions.

[Read the measured example](SUMMARY.md) or inspect [the complete benchmark output](bench.txt). One test starts with 8,192 materialized records. Two larger tests operate only on compact descriptors of virtual tables.

Choose **indexed** for repeated selective reads. Choose **auto** for a small uncompressed representation of a general JSON value. Use **archive** when storage dominates and extra encoding time is acceptable. Full decoding and automatic format search can take substantially longer than ordinary JSON.

## Quick start

Run these commands in this directory. The first two work entirely in memory.

~~~sh
python3 -B check.py
python3 -B bench.py --trials 7 --clock cpu
printf '%s' '[{"id":10,"site":"N"},{"id":12,"site":"S"},{"id":14,"site":"N"}]' |
  python3 -B compact.py pack --mode indexed > example.sj
python3 -B compact.py unpack -i example.sj
python3 -B compact.py row -i example.sj 1 site
python3 -B compact.py project -i example.sj site id
python3 -B compact.py sum-int -i example.sj id
python3 -B compact.py count -i example.sj site '"N"'
python3 -B compact.py sum-by -i example.sj site id
~~~

The final three queries give `36`, `2` and `{"N":24,"S":12}`. All commands accept a file via `-i` or read standard input. Output goes to standard output with no trailing newline. Use binary-safe redirection for frames. A pipe is buffered. A seekable indexed file allows the reader to skip unrelated fields. Running `python3 -B -m structured` from the parent directory provides the same commands.

## Library use

With this directory on the Python module search path, the direct imports below work. From its parent directory import `pack`, `unpack`, `IndexedTable` and `sum_by` from `structured` instead.

~~~python
from compact import pack, unpack
from indexed import IndexedTable
from grouped import sum_by

records = [{"id": 10+2*i, "site": "NS"[i % 2], "live": i % 3 != 1}
           for i in range(1200)]
data = pack(records, "indexed")
table = IndexedTable(data)
assert table["id"].sum_int() == 1_450_800
assert table["live"].count(True) == 800
assert table.row(11, ["site", "id"]) == {"site": "S", "id": 32}
assert sum_by(table, "site", "id") == {"N": 724800, "S": 726000}
assert unpack(data) == records

with open("example.sj", "rb") as source:
    view = IndexedTable(source)
    print(view["site"].count("N"), view.bytes_read)
~~~

`view.columns` exposes field names in order. `view.records(["site", "id"])` iterates projected records in the requested key order. A view caches parsed descriptors on first use. Individual access uses `view["site"][i]` with a nonnegative index. A run lookup uses binary search. Integer differences require a prefix pass on the first random lookup. Repeated reads on a file require the caller to keep that file open and unchanged.

`sum_int()` rejects noninteger cells, including booleans. `count(x)` uses type-sensitive equality, including object key order and signed floating-point zero. `sum_by(table, key, metric)` groups integer values by string keys in first-appearance order. When the metric is constant or affine and the labels are periodic, run-length encoded or sparse, the arithmetic visits encoded segments directly. When both columns are periodic, the [Euclidean summation algorithm](PERIODIC.md) computes exact totals even when the two periods drift apart. Irregular columns fall back to scanning the two selected fields.

If the patterns are already available, call the arithmetic routine directly. This example has 8,192 logical rows. The first pattern holds each label for 17 rows and the second holds each reading for 43.

~~~python
from periodic import sum_periodic
sums = sum_periodic(8192, 17, ("east", "west", "east", "south"), 43, (13, -5, 4))
assert sums == {"east": 16541, "west": 8274, "south": 8142}
~~~

For nested JSON, [treepack.py](treepack.py) exposes a path operation. Each string selects an object key. Each `None` maps over an array, preserving its shape.

~~~python
import treepack
value = {"orders": [{"id": i, "items": [{"count": i+1}]} for i in range(24)]}
wire = treepack.encode(value)
counts = treepack.project(wire, ("orders", None, "items", None, "count"))
assert counts == [[i+1] for i in range(24)]
~~~

## Format choices

| Mode passed to `pack` | Supported input | Work performed |
|---|---|---|
| `json` | Any supported value | Validated minified JSON |
| `flat` | Uniform ordered records | Direct positional rows without a dictionary search |
| `rows` | Array of objects | Shared keys, ordered signatures, optional fields, string dictionaries |
| `columns` | Uniform ordered records | Separate descriptors for literals, series, runs, periods, sparse exceptions, booleans and more |
| `tree` | Any supported value | Recursive columns, flattening, shape groups and repeated subtrees |
| `auto` | Any supported value | Shortest generated frame among JSON, columns, rows and tree |
| `archive` | Any supported value | Also considers zlib level 6 on each auto candidate |
| `indexed` | Uniform ordered records | Seekable directory plus independent column bodies, optionally compressed when smaller |

Uniform records have exactly the same keys in the same order. Arrays with differently ordered records work with `rows`, `tree`, `auto` or `archive`. The automatic choices never exceed minified UTF-8 JSON in bytes because plain JSON is an eligible frame. Individual modes may expand. Read [FORMAT.md](FORMAT.md) for the full reversible schema, cost rules and decoding requirements.

## What is preserved

The supported input is an acyclic tree of ordinary dictionaries with distinct string keys, lists, finite floats, integers, strings containing valid Unicode scalar values, booleans and null. The codec preserves array order, object key order, missing versus present fields, nested values, Python numeric types and signed floating-point zero. It preserves parsed values. Source whitespace, escape spellings, decimal precision beyond the host parser and shared object identity are outside that contract.

Use trusted inputs. A small descriptor can expand to a large table. The convenience decoder materializes the entire result. Lower-level table readers support a `max_cells` argument, and tree decoding and projection support `max_values`. Python's recursion and integer conversion limits still apply. Selective access validates the directory and the columns it reads. Call `view.check()` to validate every field. The raw codec APIs may borrow their inputs, so keep source objects and descriptors unchanged while using them.

## Verification and benchmarks

[check.py](check.py) runs the row, tree, column, index, aggregate and baseline tests together. It verifies actual frame bytes against the minimum over applicable candidates, then decodes each and compares compact ordered JSON rather than relying on Python's loose numeric equality. Tests include omitted fields, reordering, nested arrays, mixed scalars, malformed packets, arbitrary-width integer arithmetic, independent mutable copies, metered file reads and large symbolic tables.

[bench.py](bench.py) generates all data locally. The [small fixtures](samples.py) cover regular, multilingual, heterogeneous and short inputs. An additional seeded mixed table includes irregular prices, random categorical values, long distinct strings, sequential identifiers and booleans. The harness verifies each timed result before reporting it.

~~~sh
python3 -B bench.py --scale 1 --rows 768 --trials 7 --clock cpu
python3 -B bench.py --rows 2048 --trials 7 --clock wall
python3 -B bench.py --sizes-only
python3 -B bench.py --periodic-only --clock cpu --trials 7
python3 -B rowpack_tests.py --bench
python3 -B treepack_tests.py --bench
python3 -B grouped_tests.py --bench
~~~

The size report includes the complete stored frames. The [alternative formats](baselines.py) get their format name externally, and bare zlib needs no extra marker in the comparison. The end-to-end timings include JSON serialization or parsing, dictionary and schema searches where applicable, and frame processing. The standard JSON and zlib controls use direct library calls without the package's extra validation.

The query benchmark starts from in-memory bytes, excluding one-time frame construction. Each fresh indexed query parses the directory and requested fields. The separate-array control assumes field addresses are already known. The parsed control starts with the original records in memory. The cached control reuses an initialized view. `read_B` reports logical bytes selected by the indexed reader, including the header. It is independent of physical disk read-ahead. Trial medians vary with Python version, data shape and machine load.

The grouped benchmark separately times construction and a first query on the materialized table. The two virtual cases start with known descriptors. Their timing includes no scan of a hypothetical expanded input. The [stride control](phase.py) uses near alignment to skip whole runs. The [folded sweep](periodic.py) sums one label block at a time after removing repeated joint cycles. The largest case skips that slower control. See [SUMMARY.md](SUMMARY.md) for the tradeoffs and crossover on the measured inputs.

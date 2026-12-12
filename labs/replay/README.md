# Reuse unchanged results in data pipelines

[Reusing shortest paths as a timetable changes](TRANSFER_SUMMARY.md) · [Measurements and reproduction](TRANSFER.md)

[Measurements and practical limits](SUMMARY.md) · [Engine](replay.py) · [CSV example](csv_example.py) · [Tests](check.py) · [Benchmark](bench.py)

A step can be expensive even when its result is simple. This Python library records the result under a key derived from the operation, its version, its parameters and the exact values supplied on named inputs. A later run can reuse the record, including after a process restart. For repeated changes to a fixed graph, a live session walks only edited nodes and consumers of changed outputs.

Use Python **3.10 or newer** with the standard library, including SQLite and zlib. Run these commands from this directory. No packages, data downloads or network access are needed.

~~~sh
python3 -B check.py
python3 -B bench.py
python3 -B bench.py --count 16 --size 65536 --trials 8 --json
python3 -B csv_bench.py --files 4 --rows 2048 --trials 4
python3 -B sparse.py --trials 4
~~~

## Try a pipeline

Save the following example next to `replay.py` or run it interactively in this directory.

~~~python
from replay import Node, Session, Store, run

def source(text):
    return Node("line", "normalize", "1", {"text": text})

nodes = [
    source("red blue"),
    Node("count", "words", "1", {}, {"line": "line"}),
    Node("square", "square", "1", {}, {"n": "count"}),
]
handlers = {
    "normalize": lambda p, x: " ".join(p["text"].split()),
    "words": lambda p, x: len(x["line"].split()),
    "square": lambda p, x: x["n"] ** 2,
}

with Store(":memory:") as db:
    live = Session(nodes, handlers, db)
    live.apply(mode="update")
    assert live.output("square") == 4

    same = live.apply([source(" red   blue ")], mode="update")
    assert same.executed == ("line",)
    assert same.changed == ()

    edit = live.apply([source("red blue green")], mode="update")
    assert edit.changed == ("line", "count", "square")
    assert live.output("square") == 9

    restored = live.apply([nodes[0]], mode="replay")
    assert restored.executed == ()
    assert live.output("square") == 4

    # A complete replay needs no handler implementations.
    result = run(nodes, {}, db, mode="replay", targets=["square"])
    assert result.outputs["square"] == 4
~~~

Use `Store("results.sqlite")` for persistence. Open an existing store with `Store("results.sqlite", readonly=True)` to check an earlier recording without creating a database. Use a dedicated, trusted location for the file and SQLite journals.

## Run on CSV data

[The CSV tool](csv_example.py) sums signed ASCII decimal integers by group, preserving zero and negative totals. Give it UTF-8 files with two columns and the exact header `group,value`. Each appearance of a file counts. The example below shows one file's contents.

~~~csv
group,value
red,18
blue,4
red,-5
~~~

With that file saved as `data.csv` the three commands below all print `{"blue": 4, "red": 13}` to standard output. Work counts go to standard error.

~~~sh
python3 -B csv_example.py data.csv
python3 -B csv_example.py --cache sums.sqlite data.csv
python3 -B csv_example.py --cache sums.sqlite --replay data.csv
~~~

Every invocation reads the input bytes. On a recorded run, an edit preserving size and timestamp still invalidates its parser. An edit from `+5` to `05` reruns the parser but leaves the sum reusable. A missing recording in strict mode produces a nonzero exit. Python runtime version, CSV field length and integer conversion limits are part of the CSV namespace. Normal runtime limits on field length, integer parsing and output formatting apply. Inputs are snapshotted in memory, so a streaming solution may be preferable for very large files.

## Execution contract

Each `Node(name, op, version, params, deps={}, checkpoint=False)` identifies one deterministic operation. In `deps`, keys are input names and values are upstream node names. Each handler receives `(params, inputs)`. It sees only the supplied parameters and values indexed by input name. Graph order is arbitrary. Duplicate nodes, cycles and missing dependencies are rejected before evaluating the graph.

| Explicit mode for `run` | Reads earlier values | Calls handlers | Writes new records |
|---|---|---|---|
| `fresh` | No | Every selected node | No |
| `record` | Checks consistency at commit | Every selected node | Yes |
| `update` | Yes | Only misses | Yes |
| `replay` | Required | Never | No |

* `run(nodes, handlers, db, mode=..., targets=..., namespace=...)` returns outputs, invocation keys, output digests, executed names and hits for the target closure. Omit `targets` for the entire graph. Planning validates the full graph. `fresh` needs no store. For `record` and `update`, `cache="checkpoints"` restricts storage and lookup to nodes marked `checkpoint=True`.
* `Session(nodes, handlers, db)` builds a fixed topological order and reverse edges. Its first `apply` evaluates the full graph. Later calls take complete replacement definitions for changed nodes, including simultaneous edits. Supplying every definition is also valid. Nodes absent from the patch keep their previous definitions. Use a new session for changes to node names, edges or input bindings. A session always caches all nodes.
* Choose `mode="update"` or `mode="replay"` for each `apply`. Strict session replay checks the affected region and trusts the other live values. Use a new session or a complete `run` for a full store check. A `ChangeSet` separates visited nodes, executed handlers, hits and changed outputs. `output(name)` reads one value. `outputs()` reconstructs the entire snapshot.
* Supply every semantic input. Bump `version` for code changes, include settings and library versions where relevant, and snapshot external data into parameters. Use a different `namespace` for a separate set of recordings. Missing edits, undeclared globals, timestamps, random state and unversioned handler changes can all yield stale hits. Execution order and object identity must be irrelevant. External side effects cannot be replayed or rolled back.

## Why reuse is valid

Each parameter is a JSON object or a byte string. Each output is a JSON value or a byte string. Nested bytes, non-string dictionary keys, tuples, non-finite numbers, invalid Unicode and cyclic inputs are rejected. JSON uses compact sorted keys, UTF-8, ordered lists and ordinary Python numeric encodings. Thus `false`, `0`, `0.0` and `-0.0` remain distinct. A leading tag separates raw bytes from JSON. No Unicode normalization is performed.

An invocation key hashes a versioned namespace, operation and version, sorted input names, encoded parameters and the corresponding parent output hashes. SHA-256 components have fixed length. Renaming a producer preserves reuse when its value and its consumer's input name stay the same. Switching two different values between input names changes the key. Duplicate computations can share a pending result during the same update.

With deterministic handlers and collision-free hashes, equality of keys implies equality of all handler inputs. Induction in topological order then gives the same values as a fresh computation. In a live patch a min-heap holds affected steps ordered by their original topological ranks. A changed value adds every direct consumer. Each node enters the queue at most once. By the time a node runs, every affected predecessor has finished. If the output is unchanged, downstream work on that path stops. A separate edit or another changed predecessor still queues its consumers.

For a patch visiting `r` nodes, heap work costs `O(r log(2+r))`. Add the costs of freezing supplied edits, reading incoming edges of visited nodes, scanning outgoing edges of changed nodes, hashing, SQLite access, decoding and actual handler work. A broad join or a large final result can dominate. Returning every output also costs a full snapshot. The one-time graph plan stores all nodes and edges and sorts the input names of each node.

## Storage and failure handling

The cache stores a key-to-digest binding and a single tagged payload per distinct digest. Reads check the binding checksum and the payload hash. The checks detect accidental damage. Anyone with write access can change the database, and recorded values may contain private data. Use local trusted stores. `Store.stats()` reports counts and tagged payload bytes, excluding SQLite pages and indexes. Cache history is retained with no automatic eviction.

Each batch stages new records in memory. Handler failures, strict misses or conflicts leave the prior session state intact. Writes use one SQLite transaction after the handlers finish. Recording an incompatible value for an existing key raises `ReplayConflict`. Concurrent writers can duplicate computation, then must agree on the result. Use one Store connection per thread and serialize access to each session. Distinct input consumers receive fresh copies of containers. Immutable scalars can be reused.

## Reproduce and interpret measurements

[bench.py](bench.py) runs real local compression, decompression, hashing, grouping and validation on [generated telemetry](fixture.py). A short descriptor generates each shard inside the timed compression handler. The result is a verified metadata report. The workload retains no compressed archives. A warm hit skips generation and compression. It cannot restore a discarded external file.

The 18-step sequence starts cold, repeats the base, tries five different edits with a reset after each, then revisits all five plus the base. Each trial starts with separate empty stores. The table shows medians of wall times and medians of paired time ratios. A ratio above one favors the denominator. The JSON output includes per-step raw timings, work counts, output digests, runtime versions, graph generation, edit discovery and setup timings. Every method must match every intermediate output and its expected work.

| Input | Methods |
|---|---|
| Whole graph | `direct` trusts the topological order and shares references. `fresh` runs the checked engine without caching. `checkpoints` caches only compression in SQLite. `update` caches every result. `memo` uses an optimized in-process dictionary keyed by the exact compression settings and normalized descriptor. |
| Supplied replacements | `dirty` reruns every affected descendant. `dirty_memo` adds the same specialized compression dictionary. `session` uses the general live engine with SQLite and output-based propagation. |

The clock includes execution, cache writes, edit scheduling and accessing the final report. Whole-graph engine methods include planning. Input generation, replacement discovery, initial store opening, fixed patch indexes and correctness checks are outside the main timer. All primary stores are in memory. Use [csv_bench.py](csv_bench.py) to include actual file I/O, SQLite opens and commits on a warm filesystem cache. It includes a direct streaming parser and a validated in-process dictionary holding each distinct file. Use [sparse.py](sparse.py) to see how unchanged intermediate results affect integer computations. It includes a lightweight value-aware priority queue as well as the unconditional descendant baseline.

[check.py](check.py) exercises persistence, integrity, competing writers, a deep graph, typed values and the telemetry fixture. [Graph tests](test_replay.py) cover diamonds, input bindings, strict misses and transactional rollback. [Session tests](test_session.py) compare 160 seeded edit batches against a separate interpreter. [CSV tests](test_csv_example.py) include application restarts, timestamp-preserving changes and parser limits. These are practical regression checks. Correct reuse still depends on the execution contract above.

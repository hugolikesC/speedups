# Trim a scratch cache without rebuilding it on every overflow

[trim.py](trim.py) exposes `run(evaluate, batches, max_entries)`, the same
lazy interface as [chain](../chain/README.md). This separate experiment
targets a particular cost. When K entries are resident and a one-item
batch requests a new key, replacing the whole table copies K survivors.
Here the usual operation removes the oldest entry and repairs only its
linear-probing cluster. A change in table size can still trigger a rebuild.

The [C code](trim.c) is experimental. The argument below gives expected
amortized constant **table work** per lookup, insertion or eviction under
a stated hashing model. No elapsed-time comparison is implied.

## Semantics and ownership

Use the [batched lookup contract](../../PLAN.md). Supply a deterministic
callable, a one-pass iterable of plain lists of plain string IDs, and a
positive plain integer K. Results must be safe to share. Each call to
`run` starts cold. Every ID missing at batch entry is evaluated once,
at its first occurrence. Hits move to the newest end of the recency
order. **No eviction happens until that batch has been answered.**
The retained entries are the latest K distinct touches in last-use order.

The worker owns its evaluator and both references in each occupied
slot. It snapshots the current list into an immutable tuple so no pointer
to mutable list storage spans a Python callback. Slot moves transfer
ownership without invoking Python code. The table and recency links are
consistent before the victim's references are released, since release
can invoke a finalizer. Calls back into the same worker are rejected. The
worker participates in cyclic collection. A failure after processing a
batch begins clears the private state and propagates the exception.
A rejected reentrant call leaves the active call intact. Callback `StopIteration`
becomes a chained `RuntimeError`. The driver keeps neither list as a
suspended local, even when an answer is identical to its string key.

## Backward-shift deletion

The table has a power-of-two size *m*. An entry's home is its hash modulo
*m*. Probing proceeds forward around the ring until the key or an empty
slot. A doubly linked list of slot indices records recency.

1. Detach the oldest entry from the list, leaving one hole.
2. Scan forward until an empty slot. At a live entry in position *i*
   with home *h*, move it to the hole *b* exactly when
   `(b - h) mod m < (i - h) mod m`.
3. On each move, repair both recency neighbors and the affected endpoint
   indices. Position *i* becomes the new hole.

The inequality says that a lookup would encounter the hole before it
found this entry. Moving the entry there restores its search path.
Skipped entries have paths that avoid the hole. The new hole is beyond
the repaired entries in the scan. At the first pre-existing empty slot,
no later search path could have crossed the deleted position. The final
hole can therefore remain empty. Recency order among survivors never
changes. There are no tombstones.

## Resize and cost argument

Start at eight slots on the first insertion. Grow before a miss would
exceed half load. If trimming would leave at most one eighth of a
nonminimum table occupied, rebuild directly from the K newest entries.
Every rebuild chooses the smallest power of two at least four times
the retained count, subject to the minimum of eight. A growth from
*m* to *2m* takes at least *m/4* new insertions since the last resize.
A shrink of a size-*m* table follows a growth to that size, since a
previous shrink alone leaves it above the shrink threshold. It discards
at least *m/8* entries. This pays for both kinds of occasional linear
rebuild when amortized over insertions and removals.

For the expected cost of probing, assume that distinct IDs have
independent uniform home positions at each fixed table size and that
the input sequence is independent of those hashes. The resident IDs and
the choice of oldest victim are then determined by the request history,
independently of slot layout. This also applies while rebuilding in
recency order.

Condition on the home of a particular queried ID. A maximal occupied
run of length *t* containing that home can start in at most *t* places.
All *t* occupants must have homes inside the run, because no search
crosses the preceding empty slot. Thus at least *t − 1* other resident
IDs hash into that interval. Their count *X* has
`E[2^X] ≤ (1 + t/m)^(m/2) ≤ exp(t/2)` by the load bound. Markov's
inequality gives a probability at most `2 (sqrt(e)/2)^t` for each possible
interval. Summing `2 t² (sqrt(e)/2)^t` bounds expected run length by a
constant. Searches and single deletions examine at most that run plus
one empty slot. Linearity of expectation suffices across successive
operations.

Actual string hashes need not follow this idealized model. Long clusters
can make an individual lookup or deletion linear. Hashing new strings,
comparing their contents, evaluator work, callbacks and garbage collection
are separate costs. The batch snapshot and answer list take linear space
in list length. The table uses space proportional to the distinct current
IDs plus incoming residents, with two arrays briefly live on resize.
K limits retained results at a boundary only.

## Build and verify

Use a standard GIL-enabled CPython 3.10+ main interpreter with development
headers and a C11 compiler. The [build helper](build.py) uses local tools
on macOS or Linux, with no downloads. Rebuild for each Python ABI. Run
from this directory.

```sh
PYTHONMALLOC=debug python3 -X dev -B check.py
```

This creates a temporary build. To keep a build for another harness, use
a fresh directory and the same interpreter for compilation and loading.

```sh
build_dir="$(mktemp -d)"
python3 -B build.py "$build_dir"
python3 -B check.py --built "$build_dir"
PYTHONPATH="$build_dir" python3 -B - <<'PY'
from trim import run

batches = [["a", "b", "a"], ["c"], [], ["a"]]
assert list(run(str.upper, batches, 2)) == [["A", "B", "A"], ["C"], [], ["A"]]
PY
```

In a Python harness, `build.build(directory)` returns the absolute
extension path. Put its parent on the import path before loading
`trim.py`. The private extension module is `_trim`.

[check.py](check.py) uses synthetic inputs only. A scalar model checks
first-call order and the original reference in every output column.
A separate ownership probe issues a new weakly observable token on every
miss. After the caller drops the row it checks exactly which generations
survive. It also checks the worker's GC traversal order. Cases include
a wrapped cluster where a home slot must be skipped, sustained singleton
overflow up to K = 1,024, bulk shrink, hash clusters, malformed input,
callback and finalizer re-entry, error cleanup and cycles.

All 14 tests passed under the debug allocator on macOS arm64 with
CPython 3.10.22, 3.13.18, 3.14.8 and 3.15.3. Clang's undefined-behavior
sanitizer also passed on 3.15.3. The Linux build path remains untested.

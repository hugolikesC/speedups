# Optional native scratch cache

[chain.py](chain.py) exposes `run(evaluate, batches, max_entries)`.
It implements the [one-pass batch contract](../../PLAN.md) using a small
[CPython extension](chain.c). The extension is an experiment local to this
folder. Ordinary package installation and use require no compiler.

A miss runs the evaluator at the ID's first occurrence in the batch. All
incoming answers and newly evaluated answers stay available through the
last request. Only then does the cache keep the K most recently touched
distinct IDs. This matches the scratch call sequence and the LRU state
at list boundaries. A small K bounds the final cache entry count. A single
large batch can use substantially more memory.

## Local build

Use a standard GIL-enabled CPython 3.10+ installation with development
headers and a local C11 compiler on macOS or Linux. The helper uses the
running interpreter's extension suffix and include paths. On macOS it
asks the local command line tools for the SDK if needed. Nothing is
downloaded. Run in this directory.

```sh
PYTHONMALLOC=debug python3 -X dev -B check.py
```

That command builds in a temporary directory and runs the synthetic
checks. For an explicit build choose a fresh output directory and use
the same interpreter for the build and the import.

```sh
build_dir="$(mktemp -d)"
python3 -B build.py "$build_dir"
python3 -B check.py --built "$build_dir"
PYTHONPATH="$build_dir" python3 -B - <<'PY'
from chain import run

def label(key):
    return key.upper()

batches = [["a", "b", "a"], [], ["a", "c"]]
assert list(run(label, iter(batches), 1)) == [["A", "B", "A"], [], ["A", "C"]]
PY
```

The manual build leaves the extension in the directory you selected.
Use a fresh Python process for a different build. To integrate in a
local harness, `build.build(directory)` returns the absolute extension
path. Put its parent on the import path before loading [chain.py](chain.py).

## Scope and invariants

Supply plain lists of plain string IDs and a positive plain integer K.
The evaluator must be deterministic for the stream, and its answers
must be safe to share. Validation starts when iteration starts. Errors
propagate, with callback `StopIteration` converted to `RuntimeError`
with the original cause. No partial output is yielded on failure.
`_chain._make` is an internal factory for the per-stream callable.

* A power-of-two table uses linear probing. Each live slot stores a
  string, its cached hash, a result and two indices linking the entries
  in recency order. Exact string equality resolves hash collisions.
  On a hit, moving a slot to the newest position requires no allocation.
* At least half the slots are empty. Resizing follows the chain from
  newest to oldest. A growth rebuild transfers all entries. A trim
  transfers exactly the latest K. The remaining old slots are detached
  and released only after the replacement table is coherent. There are
  no holes from deletion inside a probe sequence.
* Each live slot owns its key and result. The callable owns its evaluator,
  participates in cyclic garbage collection and rejects re-entry on
  the same instance, including from finalizers. A failed serve drops
  the private cache while preserving the original exception.
* Each plain list is copied into an immutable tuple before callbacks.
  This pins the keys even if a callback breaks the purity contract and
  changes the input list. The C loop never keeps a borrowed pointer into
  that mutable list. The driver hands over each fresh result without
  keeping either list as a generator local. An identity function is
  covered by the release checks.

Expected lookup cost is constant for well-distributed hashes. A collision
cluster can make an individual lookup linear. Copying the input and
building the output cost linear space in batch length. The table can
hold the union of the incoming cache and every distinct requested ID,
and a rebuild briefly owns two arrays. The limit counts entries. Answer sizes can vary independently. The implementation uses the regular CPython C
API, targets the main interpreter and needs a separate build for each
interpreter ABI. Free-threaded builds are excluded.

## Verification

[check.py](check.py) uses only generated inputs. A separate model computes
first-call order from membership at entry and derives the next cache by
deduplicating the request history from the right. It checks all 1,024
four-symbol word and capacity combinations, plus growth and trimming
over 15 capacities with clustered hashes, fresh equal strings, embedded
NULs, Unicode and opaque answers.

Other checks cover malformed inputs, interleaved iterators, callbacks
and finalizers attempting nested calls, another independent cache
during evaluation, destructive changes to the input inside a test
callback, exception cleanup, output release and cycles through both
an evaluator and an answer. Debug-allocator runs passed on macOS arm64
with CPython 3.10.22, 3.13.18, 3.14.8 and 3.15.3. A separate 3.15.3 run
also passed with Clang's undefined-behavior sanitizer. Linux is supported
by the build helper and was not tested in this environment.

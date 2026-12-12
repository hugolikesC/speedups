# Checked incremental queries with bounded read masks

This experimental extension evaluates ordinary Python functions. A question
can inspect current inputs and ask smaller questions. Its dependencies can
change on each evaluation. The engine retains one answer, a logical height and
a bounded set of input bits per question. It has no caller-supplied dependency
graph and no history of edit dictionaries or request tuples.

## Try it

Use a trusted local toolchain on macOS or Linux with regular GIL-enabled
CPython 3.10+, matching headers, a C11 compiler and temporary storage
supporting hard links. The build uses `CC` or the interpreter configuration.
On macOS it uses `SDKROOT` or the SDK found by `xcrun`. Run these commands
in this directory. Building is explicit. There is no installation step.

```sh
folder=$(mktemp -d)
binary=$(python3 -I -B -S build.py "$folder")
python3 -I -B -S -bb -X dev check.py --module "$binary"
```

The Python entry point `build.build(directory)` returns the absolute path of
the extension in a new or empty directory. Load only a binary you trust,
built for the same platform and interpreter. From the same shell, try
monitoring the temperature of one of three selected sensors.

```sh
python3 -I -B -S - "$folder" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from _fastqueries import make

def temperature(q, read, ask):
    if q < 3:
        return read(q)
    return ask(read(3))

sensor = make((18, 18, 20, 0), 4, temperature)
assert sensor.apply({}, (3, 3)) == (18, 18)
assert sensor.apply({3: 1}, (3,)) == (18,)
assert sensor.apply({1: 21}, ()) == ()
assert sensor.apply({}, (3, 0, 3)) == (21, 18, 21)
sensor.clear()
PY
```

The first switch leaves the answer at 18 while changing the active sensor.
The later change to sensor 1 must still reach the next request.

## Contract

* `make(initial, count, compute)` requires a plain tuple, a nonnegative plain
  integer number of questions and a callable. Each input and result is a
  plain integer in [−10¹⁸, 10¹⁸], a plain string, plain bytes or `None`.
  Booleans and subclasses are excluded.
* `apply(edits, requests)` takes a plain dictionary of input replacements and
  a plain tuple of requested questions. All indices are plain integers,
  nonnegative and below the corresponding input or question count. The
  complete batch is checked before applying any edits. Every answer sees all
  edits. Output is an ordinary tuple in request order, including duplicates.
  Empty requests still commit edits.
* `compute(q, read, ask)` must be deterministic and side-effect free. Use
  `read(i)` for inputs and `ask(child)` with `child < q`. Each active path
  can contain up to 24 questions, including the root and any cached subtree.
  Use value and type, never identity, to make decisions. Keep both callbacks
  within the computation. Do not suppress their exceptions or mutate a batch.
  Use one caller at a time per engine.
* Wrong types raise `TypeError`, out-of-range indices raise `IndexError`, and
  bad magnitudes, child order or depth raise `ValueError`. Reentry raises
  `RuntimeError`. An escaping computation error leaves the edits committed
  and discards the answer cache. Retry with `apply({}, requests)` when the
  cause is resolved. `clear()` also drops the cache and preserves inputs.
  This implementation provides only the checked path.

## Why reusing an answer is safe

A read sets bit `i % 1024`. On every child return, including a cache hit,
the parent takes the union of both read masks. A recomputation starts with
an empty mask, even when the answer will equal its old value. Each completed
entry also stores one plus the maximum child height, with a leaf height of
one. Checking current depth plus the child's saved height prevents a cache
hit from concealing an overlong path.

A batch with an effective change advances one generation while the table
exists. The engine marks the changed bits in a recent mask and records the
last generation of each changed bit. A same-generation entry is current.
For a one-generation gap a disjoint recent mask suffices. For older entries
we also check last-write generations for their set bits. No recorded bit
may have changed since validation. Under the deterministic callback contract
the same reads force the same branches and results. A folded collision can
cause extra work. It cannot hide a write to an input that was read.
Before the generation counter would wrap the engine drops the table.

The strict decrease in child numbers keeps all active entries distinct.
A miss can accumulate its new dependencies in its own cell because an
escaping error discards the entire table. The engine finishes all requested
evaluations before creating the tuple, so it never invokes a computation
while the result tuple has uninitialized slots.

The native `read` and `ask` callables use CPython vectorcall. Their borrowed
link to the active engine is checked against the current thread and revoked
when the batch ends. The callables have no owning edge back to the engine.
A retained callback is detached from the engine's pool. This is defensive
behavior, and retaining callbacks remains outside the contract. Ordinary
acyclic instances release immediately. User-created cycles involving the
compute function are visible to cyclic garbage collection.

## Costs and checks

Input storage is linear. The table reserves space for all possible questions
on the first nonempty request after creation or reset. A mask uses one to
sixteen 64-bit words according to input width. On the tested 64-bit build
the entry cost is 40 to 160 bytes per question excluding scalar contents.
A separate last-write array holds at most 1,024 timestamps. Temporary request
indices and output storage scale with the current request count. A linked
list lets reset visit only entries that held an answer before freeing the
table.

Setup for a large question space, cheap functions, many folded collisions,
long gaps with broad read masks and dense changes can reduce the benefit.
No wall-time result follows from a count of skipped evaluations.

The local checks use synthetic fixtures. Add `--public /path/to/benchmarks/requests`
to `check.py` to run the public `verification/review.py` and `G/audit.py`
checks too. On macOS arm64 the local checks passed 1,920 frames and 25,875
answers per build on CPython 3.10.22, 3.13.18, 3.14.8 and 3.15.3. They
include mask boundaries, long inactive periods, cache-hit depth, rejection,
interruptions and lifetime checks. The public review covered 4,008 frames
and 16,482 answers, and the other public audit covered 1,284 frames and
immediate release. Linux was not tested here.

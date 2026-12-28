# Connect integer pipelines to JSON output

A packing service keeps a changing box size and reports the two orders
that need the most space. The input positions identify orders. The scores
can grow beyond the range of JSON writer integers because the response
contains only the winning positions.

~~~python
from speedups.accelerator import Accelerator

engine = Accelerator(verify=True)
plan = (engine.watch(lambda units, read: (units + read("size") - 1) // read("size"),
                     {"size": 4})
              .then(lambda boxes: boxes * 12)
              .top(2))

items = (10, 3, 12, 9)
assert plan(items, {"size": 5}) == (2, 0)
numbers = plan.as_integers()
assert numbers.fields == {"size": 5}

display = numbers.emit(("first", "second"), style="object")
assert display(items) == b'{"first":2,"second":0}'
assert display(items, {"size": 4}) == b'{"first":0,"second":2}'
assert numbers(items) == (2, 0)
assert display((10**80, 2, 3, 10**79)) == b'{"first":0,"second":3}'
~~~

## Starting a stream

Call `as_integers()` on a [map or watch program](accelerator.md) with
exactly one `then`, no `key=` projections and optionally a final `top(k)`.
An existing `emit` is terminal. You can also start with
`engine.integers(score, post, initial, k)` directly. Specialization is an
explicit commitment to the [integer contract](integers.md).

* Use only plain integers for items, fields and both callback results.
  Booleans and subclasses are rejected. Use a plain tuple for each frame.
* A map uses `score(item)`. A watch uses `score(item, read)`, including
  when its initial dictionary is empty. Use nonempty plain string field
  names. Specialization fixes the set of names at that moment. Updates
  can replace existing values. Adding more fields requires a new stream.
* Keep the functions pure. Read only inside the score callback. An invalid
  read must fail the calculation. A handler that returns a fallback after
  a missing read in a generic watch must be changed before specializing.
* A derived stream gets its own copy of the parent's current fields, empty
  caches and fresh counters. Each `emit(names, *, style="rows")` also
  creates a separate writer. The terminal accepts the same inputs as its
  parent and returns bytes. It cannot derive another writer.

## Failure and recovery

~~~python
from speedups.accelerator import Accelerator

costs = Accelerator().integers(lambda qty, read: qty * read("cents"),
                               abs, {"cents": 9})
receipt = costs.emit(("total",))
first = receipt((2,), {"cents": 15})
assert first == b'[["total",30]]\n'
prior = receipt.stats

try:
    receipt((2,), {"cents": 10**30})
except ValueError:
    pass

assert receipt.fields == {"cents": 15}
assert receipt.stats == prior
assert receipt((2,)) == first
receipt.reset()
assert receipt.fields == {"cents": 9}
~~~

All labels must be distinct plain strings. Supply one per position, or
exactly k for `top(k)`. The [JSON writer](accelerated-output.md) limits
apply to the final values. Rows use sorted names, compact ASCII and a
trailing newline. They allow integers from −10¹⁸ through 10¹⁸. Object
output uses label order, UTF-8 and signed 64-bit integers. Object labels
cannot contain surrogate code points.

Field changes and numeric counters commit only after the whole reply
succeeds. A calculation, encoding or verification failure leaves the
previous fields and counters in force. The next call can rebuild its
derived state. Earlier answers stay usable. `clear()` clears caches,
the last output and counters while preserving fields. `reset()` also
restores the fields captured at derivation. `fields` gives a fresh copy
or `None` for a map. Use it outside active calls. Reading it inside a
callback raises `RuntimeError`.

## Backend and cost

The integer engine and both writers can be loaded independently with
`Accelerator.from_native(program_path=..., row_path=..., object_path=...)`.
Use trusted binaries built from matching sources for the current
interpreter. Rebuild older integer extensions to support field snapshots.
The `backend` property describes the integer calculation. Omitted native
components use the portable implementation.

Reading `fields` takes time proportional to the field count. An unverified
integer-only call takes the existing direct backend path. A JSON stream
keeps its own committed field snapshot for recovery. In unverified mode
it updates that snapshot from supplied changes only after encoding.
Writers retain their layout and last reply separately from the integer
cache budget. Verification reruns the numeric calculation and checks the
JSON against an independent encoding. Include these costs when comparing
a complete application.

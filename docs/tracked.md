# Reuse an answer until one of its inputs changes

`TrackedMap` works best when an expensive request returns often and a typical
edit touches only a small part of the input. It owns a snapshot of editable
fields. Each request can discover which fields it needs as it runs. The
mapper records those reads and retires the saved result on the first real
change to any of them.

## A fallback that changes its dependencies

~~~python
from speedups import TrackedMap

def fee(region, read):
    local = read("fee/" + region)
    return read("default") if local is None else local

fees = TrackedMap(fee, {"default": 8, "fee/West": 5})
assert fees(["West", "East", "West"]) == [5, 8, 5]
assert (fees.stats.evaluations, fees.stats.hits, fees.stats.edges) == (2, 1, 3)
assert fees.update({"fee/East": 8}) == 1
assert fees(["East"]) == [8]
assert fees.update({"default": 11}) == 0
assert fees(["East", "West"]) == [8, 5]
assert fees.update({"fee/East": None}) == 1
assert fees(["East"]) == [11]
~~~

The first eastern lookup saw a missing field, which is a dependency.
The second one returned the same number from an explicit override, so it
stopped depending on the default. Removing the override made the default
relevant again. Zero, empty text and empty bytes are ordinary stored values.

## A complete edit journal

~~~python
from speedups import TrackedMap

def product(name, read):
    price = read(name)
    return None if price is None else price * read("units")

cart = TrackedMap(product, {"units": 3, "pen": 2}, max_entries=32, max_edges=128)
frames = [
    ({}, ["pen", "pad", "pen"]),
    ({"pad": 4}, []),
    ({"units": 2}, ["pad", "pen"]),
    ({"pen": None}, ["pen"]),
]
assert list(cart.stream(iter(frames))) == [[6, None, 6], [], [8, 4], [None]]
cart.clear()
assert cart.stats.entries == cart.stats.edges == 0
assert cart(["pad"]) == [8]
~~~

Processing is lazy. Each frame applies all its edits before answering any
requests. Every result list is fresh and preserves request order, including
duplicates. Received answers may be shared with later results, so they must
be immutable or treated that way by every caller. Calls between yielded
frames affect subsequent frames.

## Contract

* Construct with `TrackedMap(fn, initial, *, max_entries=4096, max_edges=65536)`.
  The initializer copies the mapping. Use plain strings for field names and
  request IDs. Store plain integers, strings or bytes. Booleans and subclasses
  of these types are rejected. A missing field reads as `None`.
* The result of `fn(request, read)` must depend only on that request and
  calls to `read(field)`. A time, file, random number, hidden mutable global
  or dependence on object identity can invalidate this rule. Do not keep
  the reader after returning. A later call to an expired reader raises
  `RuntimeError`. Use one caller at a time. Reentry is rejected.
* Apply every change through `update(mapping)`. A value of `None` deletes
  that field. Equal replacements and absent deletions leave results intact.
  An update validates the proposed mapping before applying it and returns
  the number of retired answers. Editing the original mapping has no effect.
* If an evaluation raises, previous successful answers and committed edits
  survive. The failed evaluation is never cached. A callback raising
  `StopIteration` produces a `RuntimeError`. Treat each frame as two operations,
  an update and a batch of requests, with no automatic rollback.

## Cache budget

The mapper keeps at most `max_entries` answers and `max_edges` distinct
request-to-field links. It evicts the least recently used answer first.
An answer that needs too many links on its own bypasses the cache. Zero
entries disables admission. Zero links still permits read-free results.
The limits count live records. They do not set a byte limit on the input
snapshot, results, hash tables, temporary work or output lists.

`stats` returns a `TrackedStats` snapshot. Hits and evaluations count
successful requests. Invalidations count retired answers following edits.
Evictions count capacity removals. Uncached counts successful evaluations
that could not be kept. Entries and edges are current sizes. `clear()`
forgets saved answers and links, preserving the current data and cumulative
counters.

In an [independent memory audit](../benchmarks/changes/retest/O/README.md),
8,192 unique one-field requests retained 4,453,824 traced bytes with both
limits at 8,192. Lowering the entry or link limit to 32 reduced that to
19,392 bytes. All settings evaluated every request. The values refer to
live traced Python allocations. The process can retain other memory, and
one result can itself be large.

## When to use something simpler

In the [package comparison](../benchmarks/changes/package/RESULTS.md) on
Python 3.15, computing import destinations over 37 revisions took 9.54 ms
with direct calculation, 2.34 ms with the mapper and 2.06 ms when checking
previously read values on demand. On the other editor view the mapper was
slower than direct evaluation. Across twelve mixed workloads and two seeds,
the default mapper took 112.30 ms, against 61.32 ms for recomputation.
The class is most useful when repeated, expensive reads justify explicit
invalidation and the application also needs a cache budget.

[Source](../speedups/tracked.py) · [Public tests](../tests/test_tracked.py) ·
[Timing protocol](../benchmarks/changes/package/README.md)

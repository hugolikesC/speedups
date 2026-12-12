# Reuse a result across complete request lists

Use `map_batches` when a request ID always gives the same shareable
result and the caller already has complete lists of requests. The function
makes a single pass over the outer iterable and yields a new output list
for each input list, in request order.

~~~python
from speedups.batched import map_batches

def label(product):
    return product.replace("-", " ").title()

orders = [["green-tea", "oats"], ["rice", "green-tea", "rice"], []]
labels = map_batches(label, orders, max_entries=2)
assert list(labels) == [["Green Tea", "Oats"], ["Rice", "Green Tea", "Rice"], []]
~~~

The second list starts with tea and oats already available. Ordinary
eviction would discard tea to make room for rice and then compute tea
again. Deferring eviction lets the list use the existing tea answer and
evaluate only rice. At the next boundary, tea and rice remain available
in that order, exactly as with ordinary least recently used eviction.

## Contract

- Use plain lists of plain string IDs. Supply a positive plain integer
  for `max_entries`. Validation starts when iteration starts. Use an
  empty list for an empty batch.
- The evaluator must be deterministic and free of observable side effects.
  Return results that are safe to share. The same answer object can appear
  at multiple positions or in multiple batches.
- Each batch is stable until the corresponding result arrives. After that
  you may reuse the input list and modify the returned list. The iterator
  consumes no later input before producing that output.
- An evaluator exception ends the stream. In particular an evaluator that
  raises `StopIteration` causes a `RuntimeError`, so a partial stream cannot
  look complete. An ordinary end of the input iterable ends the results.
- For changing inputs see [map_edits](validated.md) or [TrackedMap](tracked.md).
  For a hard limit throughout every lookup use a cache with immediate
  eviction, such as Python's `functools.lru_cache`.

## Space and work

Only the last K distinct IDs and answers can be reused across batches.
Inside a batch the dictionary can hold K plus all the distinct IDs missing
at the beginning of the batch. The caller still needs space for the output
list. When the dictionary overflows the implementation rebuilds it with the
K most recently touched IDs. A large K with frequent small overflows can
make rebuilding expensive. Element sizes, temporary storage and lists that
the caller retains also count toward memory use.

A helper builds each output before handoff so a suspended generator does
not hold the old output list after the caller drops it. The [lifetime
audit](../benchmarks/batched-cache/lifetime/README.md) explains why this
differs from simply trimming the cache. The [work proof](../benchmarks/batched-cache/A/README.md)
establishes the minimum evaluation count given the required boundary state
and full batch scratch. A built-in cache can be faster when it already
fits the working set or when evaluation is inexpensive.

An [example with seventeen recurring keys](../benchmarks/batched-cache/cycle/SUMMARY.md)
compares grouping with an extra cache slot and includes the cost of computing an
optimal grouping. The [allocation comparison](../benchmarks/batched-cache/O/README.md)
uses a separate scratch implementation and 2 KiB results.

# Reuse a result when every input it read is unchanged

Use `map_edits` for a finite set of recurring requests and a complete stream
of updates. An invoice might use a customer discount if present and a
region-wide discount otherwise. Looking up a missing field is a dependency
too. Adding that field can change which inputs matter on the next call.

~~~python
from speedups.validated import map_edits

def price(product, read):
    special = read("special/" + product)
    if special is not None:
        return special
    return read("base/" + product) + read("shipping")

initial = {"base/tea": 500, "shipping": 25}
frames = [
    ({}, ["tea", "tea"]),
    ({"special/tea": 400}, ["tea"]),
    ({"shipping": 30}, ["tea"]),
    ({"special/tea": None}, ["tea"]),
]
assert list(map_edits(price, initial, frames)) == [[525, 525], [400], [400], [530]]
~~~

The first frame evaluates tea once. Adding the special price changes the
answer. While the override exists, shipping has no effect and the third
frame can reuse 400. Deleting the override makes the last request read
both the original base price and the latest shipping cost.

## Contract

- The function returns an iterator. On its first iteration it copies the
  initial state, a plain dictionary with plain string keys. Each frame is
  an edits dictionary and an ordered list of string request IDs. Each yield
  produces a new list in that exact order, including duplicate positions.
  Empty request lists still apply their edits. No later frame is consumed
  before the current output is yielded.
- Use built-in `str`, `bytes` and `int` field values. Exclude subclasses,
  including `bool`. Use `None` in edits to delete a key. Reading a missing
  key returns `None`. Use built-in lists, dictionaries and strings for
  containers, keys and IDs. The implementation assumes these types.
- Supply all edits, including edits made while a request is absent. Keep a
  frame unchanged until its output arrives. You may then reuse and modify
  the containers. The initial input and the frames stay caller-owned.
- `evaluate(request, read)` must be deterministic and free of side effects.
  Read varying inputs only through `read(field)` during that call. Do not
  keep the reader or depend on time, identity, external state or call
  counts. Return immutable answers or values safe to share. A reused
  answer may be the same object in several positions and frames.
- An exception from the evaluator ends iteration. Python's usual generator
  rules apply. The implementation does not enforce reader lifetimes or
  validate the input contract.

## Why reuse is safe

A saved request stores the value observed for every distinct key read.
If those values still match, a deterministic evaluation makes the same
first read, observes the same answer and therefore chooses the same next
read. Continuing this argument gives the same result even with branches,
indirect addresses and absence checks.

The state dictionary keeps missing and deleted keys with value `None`.
This lets its live items view check an entire saved set of pairs by subset
comparison. With Python's bytes warnings enabled the code compares typed
values explicitly. If the ordered request list is unchanged, every entry
was valid at the last yield. No edits need no check, and a single edit
requires checking just its key. Repeated IDs share one up-to-date entry.
A changed list triggers full validation of each returning request.

## Cost and alternatives

The cache retains one answer and one last read set per distinct request.
Its state retains all encountered field names, including absent ones.
The previous list and its references require space proportional to its
length. Memory also depends on the sizes of retained values and answers.
A full check can visit every key read, even to reuse a cheap answer.
Every output still costs at least one operation per position.

Use [TrackedMap](tracked.md) for entry and dependency limits, explicit
invalidation, counters and checked reader lifetimes. Evaluate directly
when requests are cheap or rarely return. See the [paired measurements](../benchmarks/changes/validated/RESULTS.md)
for the cost on known inputs, including cases where the extra work loses.

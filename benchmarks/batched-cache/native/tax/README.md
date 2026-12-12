# Matched native drivers for direct evaluation and immediate LRU

What changes when the ordinary controls process a list with one explicit C
loop? The [original controls](../../controls.py) use `list(map(fn, batch))`.
On CPython those built-ins already iterate in C. This comparison replaces
the per-row map iterator with an extension that calls `PyObject_CallOneArg`
on each string and appends each result to a fresh list. It also checks
the list and ID types and handles evaluator exceptions explicitly.

- `invoke.direct(evaluate, batches, max_entries)` invokes the evaluator at
  every position.
- `invoke.run(evaluate, batches, max_entries)` builds one cold
  `functools.lru_cache` around the evaluator when iteration starts. It passes
  that callable to the identical C loop, preserving ordinary eviction on
  each full miss. The C helper itself stores nothing between calls.

For example, on a single cold list `a b c a` with capacity two, both drivers
evaluate all four positions. Delaying eviction to the list boundary would
save the second evaluation of `a`. Compare each driver with its own original
control to assess the cost of changing iteration. A comparison of immediate
LRU with the [flat implementation](../plain/flat.c) still combines differences
in policy, cache implementation and call dispatch. This experiment cannot
isolate a pure per-call price.

## Run the checks

Use GIL-enabled CPython 3.10 or later with development headers and a
Unix-style C11 compiler configured by Python. From this directory run

```sh
python3 -B -bb -X dev check.py
```

The checks compile in a temporary directory. They cover exact output
identity and evaluation order, cold and interleaved streams, repeated IDs,
Unicode, recycled lists, weak-reference lifetimes, callback errors and input
errors. All inputs are synthetic. To reuse a build, run

```sh
python3 -B build.py out
python3 -B -bb -X dev check.py --built out
PYTHONPATH=out python3 -B -c 'from invoke import run; print(list(run(len, [["a", "bc", "a"], []], 2)))'
```

## Assumptions and measurement

Pass a positive plain integer capacity and plain lists of plain string IDs.
Keep each list stable until its output is yielded. The evaluator must be
pure, fixed throughout the stream and return shareable answers. Use a
callable compatible with the standard `functools.lru_cache` decorator for
`run`. The direct control validates capacity for the common interface.
Capacity above `sys.maxsize` is clipped to that addressable limit for LRU.
A callback raising `StopIteration` becomes a `RuntimeError` with the original
cause so no remaining requests are silently dropped. Other callback errors
propagate. The wrappers consume only the next row before yielding its
result. They hold no previous input or output list while suspended.

Use the same input rows, evaluator and capacity across controls. Start the
clock before creating each fresh stream, consume every returned row in
order and include all cache initialization. Check evaluator counts and
outputs separately. Disclose compilation and import costs separately from
the timed stream. This helper is a supplemental control for the benchmark.
It adds no dependency to the Python package.

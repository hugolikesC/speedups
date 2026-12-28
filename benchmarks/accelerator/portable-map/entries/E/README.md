# Rechecking reuse within a single batch

`run(function, items)` maps a pure deterministic callback over a tuple and
returns an ordered tuple of immutable results. It imports nothing and retains
no data between calls.

## Type check

Short inputs go directly to `map`. For longer inputs the first type must be
exactly `int`, `str` or `bytes`. A single loop checks every element against
that type using identity of the type objects. It builds no array of types and
invokes no equality or hash operation on the values. Any mismatch routes the
whole tuple through direct evaluation, even if only the final item differs.
This keeps booleans, subclasses and objects with custom comparison methods
out of the lookup.

## Local decisions

Each block of up to 1024 items gets a fresh decision. A block equal to the
preceding block, or its prefix for the last short block, can copy those
results. A possible period comes from the first recurrence of the leading
value. Repeating the proposed tile must reproduce the complete block,
including the partial tail, before evaluation can use that tile alone.

Otherwise a spaced sample with distinct keys and no cache hits suggests
direct evaluation. Sampling never calls the callback. It can miss reuse,
and the next block makes its own decision. This allows a repetitive region
to benefit after a long stretch of unique inputs.

The dictionary path evaluates misses in first appearance order and gathers
the answers by key. Equality resolves hash collisions. Membership is
independent of the result, so both `None` and `False` are ordinary hits.
A failed bulk lookup runs no callback before falling back. Callback errors
propagate. Direct evaluation also checks result length because `map` can
stop early on a callback's `StopIteration`. Both paths report that error
as `RuntimeError`.

## Costs and limits

The shared dictionary holds at most 3072 keys. A block can contribute up to
1024 more. The shared dictionary clears before a merge that could exceed
its limit. Output assembly uses linear space, with bounded block scratch
space. Type checks, slicing and sampling can outweigh reuse on cheap or
mostly distinct inputs. Cache clearing can discard useful entries, and a
period whose first value repeats inside the tile can escape detection.

Run `python3 -B -bb check.py` for call-order, error, type and result checks.

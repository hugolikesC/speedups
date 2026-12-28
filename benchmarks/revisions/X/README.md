# Lazy subdivision of byte snapshots

`engine.make(scan, merge)` returns an engine whose `apply(data)` accepts a
complete plain `bytes` snapshot. It returns the value of `scan(data)`. Calls
are sequential. Both callbacks must be deterministic and total, with
immutable results and `merge(scan(a), scan(b)) == scan(a + b)` for all bytes
including empty inputs. The engine never examines a summary.

For example, the last four bytes form an order-sensitive summary.

```python
from engine import make

engine = make(lambda x: x[-4:], lambda a, b: (a + b)[-4:])
base = b"a" * 5000
assert engine.apply(base) == b"aaaa"
assert engine.apply(base + b"bc") == b"aabc"
```

## Decisions

Each node stores the exact bytes of a span, its answer and optionally two
children in document order. The first snapshot gets one direct scan. Exact
repeats return the saved answer. Changed inputs under 4096 bytes and inputs
with neither end byte in common go straight to one scan.

For other changes, start at the root with five levels available.

1. A truncation equal to a whole child can return that child. Otherwise scan
   directly at the depth limit, if either span is under 4096 bytes, or if
   the longer is more than twice the shorter.
2. On exact extension at either end, scan only the addition and merge in
   order. Collapse the result to a leaf to avoid keeping a chain of versions.
3. Keep an exact left prefix or right suffix child if it occupies one
   quarter to three quarters of the new span. Recurse on the remainder,
   assigning it the full length change. When both children miss at unchanged
   length, recurse on both only if both outer grandchildren match exactly.
4. Otherwise try a prefix, then a suffix, of length `3 * len(data) // 8`
   within this span. Probe its two end bytes before comparing the whole
   candidate. A match justifies cutting the current span there and scanning
   the two pieces once. Later edits can reuse either child. With no match,
   scan the entire span once and discard its old subdivisions.

Every join covers two adjacent, disjoint spans in order, so the callback
law proves correctness by induction. Probes alone never authorize a hit.

## Costs and limits

For a new length of *n*, comparisons and slicing cost O(*n*) in the worst
case with the fixed depth. Scan inputs are disjoint and total at most *n*
bytes, with at most 32 scans and 31 merges per call. The retained tree has
at most 63 nodes and at most `6n` bytes of payload, plus opaque summaries.
Old and new trees can coexist during a call. Callback costs are additional.

The size threshold is a heuristic. Callback costs are unobservable. Cheap
scans, expensive merges, edits at both ends or shifting edit locations can
make subdivision unhelpful. Promotion scans the whole affected span and
only offers reuse on a later call.

Run `python3 -B check.py` from this directory to replay the checks.

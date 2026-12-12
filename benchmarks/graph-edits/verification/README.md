# Adversarial checks of strategy F

Run from this directory with Python 3.10 or newer. The tests import
only [F](../F/candidate.py) from the study and use the standard library.

```sh
python3 -I -B -S -bb check.py -v
python3 -I -B -S -bb check.py --memory
```

## Stale values and changing schedules

A separate evaluator writes all edited inputs and runs every operation
in declaration order. After each frame it checks target types, contents
and order, plus every intermediate slot that can affect a target. It
keeps the old answers for later checks. Selected cases also record the
invoked operations to detect duplicate visits and verify which schedule
ran. Other cases use the original callbacks. Assertions about strategy
F's internal state are specific to this implementation.

The checks force the following transitions.

* A 120-operation chain has inputs reaching suffixes of lengths 10, 11,
  12, 13, 104, 105 and 120. This tests both sides of the selector's 1/12
  and 7/8 cutoffs and the strict 10% learning threshold. Some edits have
  identical immediate events. Others have different events but identical
  descendants. Two edit-size groups overwrite and reuse the same cache.
* Eight changed sources out of ten live ones trigger a broad pass. A gate
  appears after the eighth replacement in the next dictionary. Redundant
  and irrelevant edits then leave only seven live changes. A later
  cancellation returns a group to events. Reopening the gate exposes any
  stale upstream value.
* Static branches isolate the exact 80% work boundary, one-third equality
  stops, operation 16 and the distinction between two and three stops.
  Direct inputs, duplicates, zero-argument nodes, empty targets, signed
  integer limits and transitions among bytes, strings and None exercise
  the output flag. Another update leaves a four-operation gap before
  several pending branches. A clamp checks reuse of an older complete
  plan after an intervening equality stop. Generated cases reuse an edit
  dictionary and an unhashable function while varying batch widths
  around powers of two.
* At the index cutoff a fresh suffix repeatedly replaces a previously
  materialized plan. The same graph with one unused input takes the
  linear-storage fallback.

The cached visit list is safe when its creation had no equality stops.
In this case every visited operation activated all its children, so
the list covers the entire descendant closure of those starting events.
A later sweep may do extra work when equality stops become possible.
Building the index clears the old event trigger before the cache starts
representing descendant masks. A switch to a full suffix must start at
the earliest pending operation, since all its predecessors have already
settled. The checks exercise these invariants. They cannot prove correctness
for every graph.

## Memory diagnostic

The optional probe starts tracing Python allocations after constructing
the input graph description. Of 6,144 inputs, 6,100 feed both ends of a
2,048-operation chain. The other 44 feed distinct interior positions.
The initial change reaches the whole chain. Two cycles each change and
reset every interior source, creating a different partial selection
on each pair. A separate sum formula checks every output.

The product of operation count and total slot count equals 2²⁴ here.
Adding one unused input exceeds the cutoff. The probe reports live bytes
before varying selections, after each cycle and a peak, with no required
platform-specific number. For example, one CPython 3.13.18 run retained
16,141,956 bytes after each cycle at the boundary and 395,956 bytes with
one extra input. The jump reflects the representation choice. The second
cycle showed no retained growth on that run. These figures exclude the
original graph description and do not measure resident process memory.
The cutoff limits logical mask dimensions. It cannot bound total memory
for arbitrary callbacks, input sizes, fan-out or retained answers.

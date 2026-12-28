# Exact replay in a first-batch map

`run(function, items)` returns the mapped values in input order. It assumes
a plain tuple, a pure callback and immutable results. Every call begins
empty and the module imports nothing.

Short batches go directly to `map`. Before comparing or hashing any
other input, the code checks every element's type by identity. Only
uniform batches of exact integers, strings or bytes qualify for reuse.
A single boolean, subclass or foreign value sends the entire batch to
direct evaluation. Even the last item can change this decision.

## Local decisions

Each block of up to 512 positions gets a fresh decision. An initial run
of unique items cannot disable reuse farther along.

* A block that equals a saved block, or its prefix for a short final
  block, can copy the matching replies.
* A repeated first item suggests a period p. Equality of the two slices
  offset by p proves that every position from p onward equals the item
  p places earlier. The prefix replies therefore repeat, including any
  final partial copy. A constant block needs just one representative.
* Other blocks can use a value table. Repeated items and overlap with
  recent work suggest when to build it. Finding the final item in
  the last saved block can populate the table from its known replies.
  Sparse-looking blocks can instead go directly to `map`.

The probes affect cost only. Dictionary lookups require equal keys,
including on hash collisions. Missing keys run in first-occurrence
order. A miss or eviction can cause recomputation at a later position.
An incomplete map result signals a callback that raised `StopIteration`
and becomes `RuntimeError`. Other callback errors propagate.

## Limits

The history holds four blocks. The table retains at most 1,536 keys.
Even counting the current block separately, these cover at most 4,096
distinct inputs. Temporary slices and missing-key lists use only keys
from those blocks. Output storage grows with the requested reply.
Expected work is linear apart from callback, hashing and comparison costs.

Repeated blocks and short cycles can avoid both callback calls and
individual table lookups. Unrelated blocks still pay for type checks
and probes. Repetitions away from the probes can go undetected, and an
early duplicate can suggest the wrong period. Cheap callbacks or a
working set larger than the table can favor direct evaluation.

Run `python3 -B -bb check.py` for the differential and error checks.

# Reduce an edited sequence in order

If an application already knows which records changed, it can replace just
that range. Each call returns one summary of the entire current sequence.
There is no need to submit a list of all record IDs or a new snapshot
after each change.

~~~python
from operator import add
from speedups.accelerator import Accelerator

# Each record contains a quantity and an integer price in cents.
cart = Accelerator().edits(lambda line: line[0] * line[1], add, 0)
assert cart.apply(((2, 125), (1, 70), (3, 40))) == 440
assert cart.edit(1, 2, ((2, 70),)) == 510
assert cart.batch(((0, 1, ()), (1, 1, ((1, 20),)))) == 280
assert cart.stats.length == 3
~~~

The batch deletes the first line, then inserts a new line at position one
in the shortened cart. The final lines cost 140, 20 and 120 cents.

## Order matters

Supply `project(item)`, `merge(left, right)` and an identity value. The
engine combines adjacent summaries in order. A merge must be associative
and the identity must work on both sides. Commutativity is optional.

For example, represent a transformation `x ↦ a x + b` as the pair `(a, b)`.
The rule below applies the left transformation first. Swapping two records
can change the answer.

~~~python
from speedups.accelerator import Accelerator

def compose(left, right):
    a, b = left
    c, d = right
    return a * c, b * c + d

pipeline = Accelerator(verify=True).edits(lambda step: step, compose, (1, 0))
assert pipeline.apply(((2, 1), (3, 4))) == (6, 7)
assert pipeline.batch(((0, 1, ()), (1, 1, ((2, 1),)))) == (6, 9)
assert pipeline.apply(()) == (1, 0)
~~~

Use pure, deterministic callbacks defined on every valid item or summary.
The projection depends only on its item. It cannot observe a changing
position, a mutable global price list or a caller's identity. Multiple calls
can be skipped, shared, or grouped differently. If an input depends on a
version or a rate, include that information in the item.

The supported values are `None`, plain integers, booleans, floats, complex
numbers, strings, bytes and nested plain tuples of these. This applies to
items, projected values, the identity and intermediate summaries. Keys
distinguish types, signed zero and floating-point bit patterns. Ordinary
floating-point addition can give different answers under regrouping. Use
exact integer units when exact totals matter.

## Stream operations

* `apply(items)` installs a complete plain tuple. Use `()` for an empty
  sequence. The first call establishes the sequence.
* `edit(begin, end, replacement)` replaces the half-open item range
  `[begin, end)`. Offsets are nonnegative plain integers in the current
  sequence. Equal offsets insert. A plain empty replacement tuple deletes.
* `batch(edits)` takes a plain tuple of `(begin, end, replacement)` triples.
  Each triple uses the offsets after all earlier triples. The batch returns
  one final answer. New items removed by later triples before evaluation
  need no projection. All replacements must still contain valid values.
* `clear()` releases all current records, summaries and memoized projections.
  It keeps cumulative work counts. Call `apply` again before editing.

Use one caller at a time. An edit before an initial snapshot raises
`RuntimeError`. Invalid types raise `TypeError` and invalid ranges or triple
lengths raise `ValueError`. Validation, callback and verification failures
leave the earlier sequence, projection cache and counters intact. A callback
raising `StopIteration` becomes a `RuntimeError`.

## How reuse works

The default `auto` strategy and `reuse` keep the active sequence in a
balanced tree. Blocks hold 16 to 32 records, except for a smaller sequence
that fits in one block. Each record keeps its projection. Each internal
node keeps the ordered merge of its children's summaries.

A length change cuts the tree at the two boundaries, preserves untouched
subtrees and balances the result. Equal-length changes can preserve the
tree shape and skip individual unchanged positions. When a new projection
or aggregate equals the previous one, ancestors can reuse that value.
A batch creates temporary paths first and evaluates only its surviving
nodes. The old tree remains usable until the transaction succeeds.

`Accelerator(capacity=4096)` allows up to 4,096 extra projected values,
evicting the earliest inserted first. A transaction can stage up to as many
new entries before committing. A capacity of zero disables this extra
memoization while preserving the active sequence and its summaries. The
limit counts entries. Large values can still use considerable memory.
In `auto`, if an incoming
replacement span exceeds capacity and the first 32 required lookups miss,
the engine bypasses the extra cache for that transaction. `reuse` keeps
using it. `direct` maintains a plain tuple and performs a complete left fold
on each call, including repeats.

Enable `verify=True` to check the current sequence against a direct tuple
update, compare the result with a fresh left fold and test the identity on
both sides of this result. These checks can expose mistakes. A finite run
cannot prove the laws for all possible inputs.

## Reading the cost

An explicit point replacement normally needs at most one projection and
one block plus a logarithmic path of merges. Full snapshots need to inspect
the supplied items to locate matching ends. Several separated changes of
different lengths can force a broad rebuild. Large summaries such as entire
concatenated strings can also make each merge expensive. Specialized running
totals with constant-time corrections may be faster for simple additive jobs.

`stats` is an immutable record. `calls` counts transactions and `edits`
counts individual explicit triples. `direct_items` counts the items that a
complete fold would project on each successful call. It equals `projected`
plus `hits` plus `reused`, counting actual projections, extra cache hits and
projections kept in the sequence. `merges` counts actual merge calls.
`verified_items` counts the extra reference projections separately.
`entries` and `length` give the current extra cache size and record count.
`strategy` is the latest route, one of `empty`, `direct`, `build`, `patch` or
`replay`.

The sparse replacement test starts with 65,536 records and makes 100 point
changes with the extra cache disabled. Including the first answer, it uses
65,636 projections and 69,735 merges. Folding all records each time would
require 6,619,136 projections and 6,619,035 merges. These are callback
counts. Elapsed performance also depends on the cost of the callbacks,
validation, allocation, comparisons and tree maintenance.

## Shifted windows and native execution

A full snapshot first compares matching ends. For larger changed regions the engine can recognize a few disjoint replacements or a long window shifted to one side. A short sample proposes a possible alignment. The engine checks the full retained range for exact equality before using it. A bad guess can add work. After explicit edits the next full snapshot may require reconstructing the previous sequence to compare it.

The Python implementation is the default. Optional C loops handle exact validation, comparisons, table lookups and block reductions. Callback functions still run as Python code. Build the complete set with `Accelerator.build_all` or build just the reduction helper as follows. Keep each build local to the interpreter and load only binaries you trust.

~~~python
from operator import add
from tempfile import TemporaryDirectory
from speedups.accelerator import Accelerator
from speedups.fastedits import build

with TemporaryDirectory() as tmp:
    engine = Accelerator.from_native(edit_path=build(tmp), verify=True)
    total = engine.edits(abs, add, 0)
    assert total.backend == "native"
    assert total.apply((-3, 1, 2)) == 6
    assert total.edit(1, 2, (-4,)) == 9
~~~

The [paired study](../benchmarks/accelerator/edits/next/RESULTS.md) found that both implementations improved on the earlier checked version in all 14 full streams with each interface on each tested interpreter. On complete snapshots the native helper took 132 ms against 1,725 ms for the earlier code on CPython 3.13, summing the 14 medians. The faster of two simpler controls took 143 ms in total, and won five of the comparisons. With explicit edits the native helper lost ten of fourteen to the faster of a block editor and a specialist. The study measured already loaded code on one arm64 Mac. Compilation and loading are extra costs.

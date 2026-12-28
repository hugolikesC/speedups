# Checked ordered reductions with less repeated validation

The earlier comparison exposed two different costs. Its CPython 3.13
invoice stream at seed 649103 took 198.45 ms on complete snapshots and
6.80 ms on explicit edits. The caller supplied more information in the
second case. In the rolling monitor stream the snapshot path made 465,989
merge calls even though only two different items needed projection.
On the first balance answer, building the old index took about 16 ms
against 2.25 ms for a simple block editor. These figures describe the
previous code on one host. This candidate has no measured speed claim.

## Scope

The replacement keeps the existing `Edited` constructor, `apply`, `edit`,
`batch`, `clear` and `stats`. Pass a pure projection, an associative binary
merge and a two-sided identity. The projected result depends only on the
value of its item. All summaries and inputs must be plain immutable scalars
or plain nested tuples of them. Byte strings, text, integers, booleans,
floats, complex numbers and `None` are distinct kinds. The caller must
accept arbitrary associative grouping, including for floating-point values.
Use one caller at a time. A batch uses sequential current offsets and
returns one final result. Supply a complete tuple first.

~~~python
from operator import add
from speedups._edited import Edited

e = Edited(lambda x: x[0] * x[1], add, 0)
assert e.apply(((3, 20), (2, 11))) == 82
assert e.batch(((0, 1, ((1, 15),)), (1, 2, ()))) == 15
assert e.apply(()) == 0
~~~

In a package containing the three candidate files and the regular
`speedups._native_build` module, the optional backend uses a trusted binary
for the running interpreter. This example keeps its temporary file alive
while the engine runs.

~~~python
from tempfile import TemporaryDirectory
from speedups import fastedits
from speedups._edited import Edited

def compose(left, right):
    a, b = left
    c, d = right
    return a * c, b * c + d

with TemporaryDirectory() as tmp:
    ops = fastedits.load(fastedits.build(tmp))
    e = Edited(lambda step: step, compose, (1, 0), native=ops, verify=True)
    assert e.apply(((2, 1), (3, 4))) == (6, 7)
    assert e.edit(0, 2, ((3, 4), (2, 1))) == (6, 9)
~~~

The wrapper targets ordinary GIL-enabled CPython 3.10 or later on macOS
or Linux with Python headers and a C11 compiler. The Python implementation
needs no compiler. The binary is private to this helper API. Only load
local code you trust.

## Why retained work is valid

* The old sequence is already valid. A value identical to a retained
  object is immutable. A different object can take its place only after
  an exact type and value comparison. The comparison descends into tuples,
  checks the components of floating-point numbers by representation and
  never calls equality on unknown input classes. Thus a match proves both
  validity and interchangeability. A replacement goes through ordinary
  validation before any projection runs.
* Trim equal ends of complete snapshots. For large interiors of equal
  length, an iterator over object identities can isolate up to 32 changed
  positions and combine nearby edits. For a rolling window or a deletion
  paired with an insertion, try overlaps up to 256 items short of the
  maximum. Short probes only select candidates for up to four complete
  overlap checks. A retained overlap must compare exactly, even when
  the application reconstructed its items. If no alignment succeeds,
  replace the unmatched interior and check equal positions in its blocks.
  These limits affect work only. They never permit approximate reuse.
* A changed path through the balanced tree points to old subtrees until
  its private replacement is complete. For equal-width changes each
  block can retain projected values at matching positions. For a wide
  insertion only the edges mix old and pending entries. An unchanged
  summary stops further work above it whenever both children agree.
  Items inserted and removed within a batch still undergo validation.
  They need no projection.
* Validate each callback result without allocating a second nested key.
  Construct keys only on demand for the extra projection cache. For
  exact built-in `operator.add`, `min` and `max`, a successful call on
  allowed plain values always yields an allowed value. Consequently
  `functools.reduce` can perform all binary calls in one block directly.
  Wrappers and all other reducers keep validation after each call.
* In the optional C loops, a block can stage new cache entries only after
  the adaptive decision and when every remaining position would fit even
  if all missed. The committed map is read-only throughout evaluation.
  Evictions, publication and accounting stay in the Python transaction.
  Failed validation, callbacks and verification leave the previous
  sequence, cache and counters intact. A callback raising `StopIteration`
  raises `RuntimeError` at the interface.

The usual `auto`, `reuse`, `direct` and `verify` options remain available.
The extra cache uses FIFO insertion order. In `auto`, if the supplied
replacement count exceeds capacity and the first 32 required lookups
miss, that transaction bypasses further memoization. In snapshot mode
that count is the number of incoming records across discovered splices.
`direct` folds the complete sequence from the left. `verify` additionally
checks the reconstructed sequence, a fresh left fold and both identity
laws. The helper preserves the same callback policy and counters as the
new Python implementation.

## Limits

A point edit normally changes one block of at most 32 records and a
logarithmic path of summaries. A full snapshot can require linear scanning
even when no result changes. Switching from explicit edits back to
snapshots can require flattening the old tree. The current tree stores
each item and projection, with an aggregate at each node. The latest
input tuple can also remain live. An update temporarily keeps the
previous tree and its changed paths. The extra cache and transaction
staging each hold at most the configured capacity in entries.

An index can lose to simple arithmetic, a running total, contiguous
built-ins, high churn or broad changes that evade discovery. Large
summaries can be expensive to merge or validate. The shifted-window
probe can visit a few incorrect candidate ranges before falling back.
No discovery policy makes a snapshot as informative as an explicit
change. All costs need a comparison within the supplied input format.

## Check the candidate

Run from the directory containing this file. The script uses a temporary
package copy and imports the release tests from a trusted checkout.

~~~sh
python3 -I -B -S -bb -X dev check.py --checkout /path/to/speedups
python3 -I -B -S -bb -X dev check.py --checkout /path/to/speedups --pure
python3 -I -B -S -bb -X dev check.py --checkout /path/to/speedups --rounds 2000
~~~

Checks include signed zeros and NaN payloads, malicious subclasses,
false shift probes, invalid intermediary outputs, failed transactions,
reference release, exact cache order, associative affine composition,
tree structure and work counts. Each random setting gets the requested
number of transactions. The test script never samples performance.

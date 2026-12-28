# One lazy evaluator for editable intervals and repeated steps

Use `Interval` to combine an existing block calculation with a rule for
joining two adjacent results. It initially stores the supplied tuple.
It can reuse work across overlapping ranges, after replacements and
within a long repetition of the same operation. This module uses only
Python 3.10+ and the standard library.

## Example

A two-state scanner counts transitions from zero to one. The incoming
state is the previous bit. This lets an interval count a transition at
its left boundary.

```python
from operator import add
from interval import Interval

def rises(bits, offset, previous):
    total = 0
    for bit in bits:
        if previous == 0 and bit == 1:
            total += 1
        previous = bit
    return previous, total

view = Interval((1, 0, 1, 1), rises, add, 0, states=2)
assert view.query(0, 4) == (1, 2)
assert view.query(2, 4, 1) == (1, 0)
assert view.repeat(0, 10**12) == (1, 1)
view.replace(((1, 1),))
assert view.query(0, 4) == (1, 1)
view.clear()
assert view.query(1, 1, 1) == (1, 0)
```

## Contract

Construct `Interval(items, scan, join, identity, *, width=128, states=1)`.
Use an exact tuple of immutable items and positive plain integer width
and state count. States are plain integers in `range(states)`. A
stateless reduction always returns state zero.

* `scan(piece, offset, state)` receives a nonempty tuple of consecutive
  items, the absolute position of the first and the incoming state. It
  returns an exact pair of outgoing state and immutable contribution.
* `join(a, b)` combines the left and right contributions in that order.
  It must be associative with the supplied two-sided identity.
* `query(lo, hi, state=0)` scans the half-open interval. Empty intervals
  preserve the input state and return the supplied identity.
* `repeat(index, count, state=0)` visits a single item up to 2⁶³−1 times.
  Every visit keeps its original index. Count zero is the identity.
* `replace(edits)` accepts a tuple of plain (position, value) pairs. It
  checks all positions before writing, then commits in order. The last
  replacement for a repeated position wins. Values are compared by
  identity or exact built-in integer equality when skipping unchanged
  edits. The first nonempty edit batch copies the backing tuple to a list.
* `clear()` drops summaries and admission history while retaining the
  current items. `cache_info()` reports current entry counts and whether
  the array index is active.

The caller must supply deterministic, side-effect-free operations over
immutable values and use one caller per instance. For any split, scanning
the left piece to get `(q, a)`, then scanning the right piece from q
with its correct offset to get `(r, b)`, must give exactly
`(r, join(a, b))` for the unsplit input. No dependence on object identity,
mutable external data or an arbitrary chunk boundary is allowed. The
evaluator checks callability, pair shape, range bounds, state numbers
and reentry. Purity and the algebraic laws are application obligations.
Errors propagate. Completed child summaries may survive a failed scan.
After an interruption during writes, discard the instance if the full
batch must be atomic.

## What is cached

Small queries shorter than two blocks use the original scanner. Longer
queries can reuse up to 32 exact answers. The first uncached long query
starting in each region of eight blocks goes directly to the scanner.
A second long miss from the same region or a ninth distinct region
activates indexing. No initial tree construction is needed.

When active, the evaluator scans partial edges directly and splits
the interior into aligned power-of-two groups of blocks. A whole-array
query can also use a single root with a clipped last leaf. The cache
key includes the incoming state. For an array node, its two children
are adjacent. For a repetition node, its two children represent the
same shorter repetition. Both use the same recursion. The left child
supplies the state for the right. Only reached states need entries.
Induction on the height gives the split law at each node. Combining
the pieces in order proves the same result for an arbitrary interval
or a binary expansion of a repetition count.

Edits retire all exact interval replies and each changed block's path
to the root, including every cached state. They also retire powers of
edited items. Any cached ancestor requires both of its present children
to have been cached earlier. As a result, invalidation can stop at the
first missing node on a path. Changes touching half the blocks or more
reset the index. A reset includes the cost of releasing old entries.

For B array blocks and S possible states, at most
`L = max(16384, 4*B, 63*S)` node-state pairs are kept between calls.
When a call exceeds L, all summaries are dropped at its end. During
one call the additional entries are at most four per array block for
one range, or 63 per possible state for a repetition. These bounds
count entries. The memory and arithmetic costs of each contribution
still matter. Use compact summaries. Repeating a string by materializing
its full output would also materialize its full storage cost.

A first uncached repetition uses at most S distinct one-step scans and
O(S log(count + 1)) node work. Existing powers can serve subsequent
requests in O(log(count + 1)) lookups and joins. A cold range can still
read every item. A fully cached range uses O(log(B + 1)) nodes plus
at most two partial blocks. Sparse invalidation walks at most one
tree path per distinct affected block and up to 63 power levels per
edited item. This assumes ordinary dictionary costs. Callback work
and result assembly are additional.

## Three adapters

`adapters.make(study, spec)` returns an engine with `apply(request)` for
valid inputs from the corresponding study. Domain-specific code supplies
the scan, contribution rule and final reply shape.

* **sets** ranks IDs by descending score, breaking ties by lower ID.
  For d bits sufficient to hold an ID, sorting `ID - score * 2**d`
  ascending gives that exact order, including for negative scores.
  Every record dropped from a block's first k already has k better
  records in that block. Therefore retaining the first k after every
  join gives the same ranking under every grouping. Width is at least
  k, so cached records across the array tree take linear space.
* **runs** makes each event symbol an item. The state is the current
  machine state and the contribution is a signed Python integer. Runs
  pass their outgoing states forward. Each request starts independently.
* **lookups** combines pairs by lowest value then lowest absolute index.
  Empty intervals return `(None, None)`. A batch retains all duplicates
  and input order.

The evaluator still pays for dispatch, validation, tuple slices, joins,
invalidation and output. Short intervals, few repeated states, dense
changes or a large k can favour direct built-ins. The tests check the reported answers.
They make no runtime comparison.

## Checks

Run from this directory. The optional development argument points to a
trusted directory containing `sets/development.py`, `runs/development.py`
and `lookups/development.py`.

```sh
python3 -I -B -S -bb test_interval.py --diagnose
python3 -I -B -S -bb test_interval.py --development ..
```

The standalone checks include all interval splits at selected array
sizes up to 13 and midpoint splits on larger arrays. They also exercise
multiple widths, noncommuting state transitions, clipped leaves, mixed updates,
empty and repeated ranges, large exact signed sums, invalid calls,
recovery and acyclic release. The diagnostic counts positions handed
to the scanner in a 4,099-item sum. The initial miss and index admission
each consume 4,099 items. A later one-item change consumes 64, and the
unchanged repeat consumes zero. This is a count of callback inputs only.

The optional replay compares all ordered outputs on both development
seeds against direct sorting, bounded stepping and exhaustive minimum
search. It also interleaves two engines and clears one periodically.

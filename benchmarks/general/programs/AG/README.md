# Refreshing ordered views after single-record edits

Keep one integer mask per table slot. Bit j records that view j read this
slot. When an edit arrives, the mask identifies the views to recompute
without scanning the other views. The same code handles arithmetic,
indirection and data-dependent walks.

## Contract

Each payload is `(operation, initial_table, views, edits)`. Indices are
zero-based and nonnegative. An edit `(slot, value)` replaces one record
without moving other slots. Each function returns a tuple of snapshots,
starting with the initial answers and including one after **every** edit,
even an unchanged write. Each snapshot is a tuple in the original view order.

* `basket` uses product records `(unit_cents, promotion_slot)` and promotion
  records `(minimum_quantity, percent)`. A view contains `(product_slot,
  quantity)` lines. Once a line meets its threshold, deduct the percentage
  of that line's subtotal rounded down to whole cents.
* `keypad` replays a byte string of keys 0–3 from state zero. Table slot
  `4 * state + key` gives the next state. Return the final state.
* `height` stores grid width at slot zero followed by row-major elevations.
  A view `(x, y)` uses quarter-cell coordinates with four valid surrounding
  samples. Return the bilinear interpolation rounded to nearest integer,
  with half ties upward.

For example, a promotion change followed by a product price change gives

```python
from trial import direct, strong, optimized

job = ('basket', ((2, 20), (100, 0)), (((1, 3),), ((1, 1),)),
       ((0, (2, 10)), (1, (120, 0))))
assert direct(job) == strong(job) == optimized(job) == (
    (240, 100), (270, 100), (324, 120))
```

## Controls and correctness

Direct recomputes every view on an actual change using plain list indexing.
Strong records the exact set of slots last read by each view. It checks
membership once per view per change and reevaluates only affected views.
Both incremental methods discover their dependencies while evaluating
the first snapshot. After two consecutive actual changes each flagging
more than half the views, both rebuild directly from the current edit on.

Optimized clears only the edited slot's mask and reevaluates the flagged
views, registering every read again. Other masks can retain obsolete bits
until their slots change. This saves removal work at the cost of possible
extra evaluations. Bit positions preserve duplicates and output order.

The invariant is that each current dependency has a bit set. A view
without the edited slot in its read set sees the same sequence of values,
so its path and result stay valid. Every flagged view registers its current
reads even when its result stays equal. This maintains the invariant.
Views must be pure, with all changing inputs available through indexed
reads. Missing edits, mutating records in place or changing the view list
would require rebuilding.

## Costs and replay

For Q views and T slots, all paths copy the T records by reference and
compute Q initial answers. Before fallback, strong performs Q set lookups
per actual change. Optimized looks up one mask and visits its set bits.
Mask operations can cost up to the number of integer limbs spanning Q bits.
The index uses T references and at most T masks of Q bits each. A large
view count, many obsolete bits or frequent shared changes can erase the
benefit. Constructing a fresh output snapshot copies Q references. With
no flagged views the immutable snapshot is shared. All state is local to
one call.

Run `python3 -B check.py` here with Python 3.10 or newer. The checks use
seeds 1 and 2, verify complete snapshots, and report view evaluations
including initial discovery and fallback. The four streams use 64 views
and 120 edits each. The fourth changes one storewide discount used by every
basket, so the index adds work before fallback.

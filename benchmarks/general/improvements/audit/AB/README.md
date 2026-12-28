# When a FIFO quote changes the type of its balance

The group index returned different replies from direct execution on five
positive-quantity jobs. The smallest example needs one row, one request
and no edits.

```python
job = ("fill", (0,), ((1, 1),), (((), 0, 0.5),))
expected = ((((1, 0.5),), 0.0),)
observed = ((((1, 0.5),), 0),)
```

The original contract specifies integer labels and dispatch coordinates.
It describes stock and orders as positive quantities. The example uses a
half-unit order against a whole unit of stock. A check using ordinary tuple
equality misses the difference because Python considers the two zeros
equal. The audit compares types at every nesting level. Two half-unit lots
with an integer order and a single order for an exact rational half also
expose the problem. With an integer-only convention for stock and orders
these examples would be outside scope.

## Why the stop condition matters

The quote shortcut checks whether the current lot can cover the order.
If so it returns an integer zero immediately. Direct execution subtracts
the picked amount and checks the resulting balance. Subtraction determines
both the type and the stopping point.

On the tested Python build, stock of `float(2**53)` followed by one more
unit and an order of `2**53 + 1` changes the picks themselves. The first
lot compares smaller than the order. Mixed subtraction rounds the balance
to `0.0`. Direct execution stops there. The shortcut continues and adds
a pick of `0.0` from the second lot. This is a compatibility test against
the specified direct function. Neither result establishes that floating
point is suitable for inventory accounting at this scale.

A repair can keep the prefix index and its cached reply boundary. Replace
the arithmetic inside the lot loop with the same operation sequence as
direct execution.

```python
taken = min(remaining, available)
picks.append((lot, taken))
remaining -= taken
if not remaining:
    return (tuple(picks), remaining), i + 1
```

If the loop runs out of lots, return the computed balance with the full
row count as the boundary. The independent single-bin implementation in
`audit.py` uses this arithmetic and matches all five numeric examples,
including repeated quotes separated by moves.

## A costly edit after an early decision

The integer tests also isolate an issue with maintaining a discovered
prefix long after the consumer stops needing it. A bin has 512 one-unit
lots. An order for 513 discovers all positions. A one-unit order then
finishes at row zero. Move row one out of the bin and back on alternate
requests for 127 requests, repeating the one-unit order each time.
Finish with another large quote to test recovery.

Every short reply remains valid. The long position list still needs a
deletion or insertion at index one on every move. Both operations shift
510 surviving positions, giving 64,770 shifted references by construction.
Direct execution examines only row zero for each short quote. For N rows
and E such edits, maintaining the list takes order EN shifts even though
the two wide reads and all short reads need only order N + E label visits.

One alternative is to retire the discovered suffix when a move changes
membership inside it. Keep positions strictly before the edit, reset the
discovery boundary to that edit and search the current labels if a later
order reaches it. Earlier positions are still accurate. The first move
in this example discards 511 positions. Subsequent moves at the boundary
need no list changes. The single-bin demonstration counts 1,023 label
visits, including the final recovery scan. It also copies the labels,
constructs the picks and drops the retired references. These are work
counts with different costs, without an elapsed-time comparison.

Retiring a suffix can lose badly if every subsequent read needs that
suffix. A useful policy would consider retirement only beyond the latest
reply boundary when the predicted shift is large. This tradeoff also
arises when a scheduling queue alternates between full exports and
requests for the first eligible appointment.

## Reproducing the audit

Run `python3 -B audit.py` with the paths to `trial.py` and `improved.py`
in order. The audit exits unsuccessfully on any mismatch after printing
the offending jobs and complete replies. An independent implementation
rebuilds membership at every query, ranks vehicles by distance and row
index and preserves all prior answers.

The 4,536 exhaustive histories cover every binary labeling of two rows,
every ordered sequence of zero to two binary assignments, both targets
and all pairs from three arguments per application. Each history returns
to its initial labeling. Other integer cases cover empty tables, empty
streams, early decisions, ties, collisions in the selected byte, wide
signed labels, index completion, disappearing groups and the dense edits
above. All 27,517 replies on 4,552 integer jobs agreed. Adding five numeric
jobs gave six differing replies among 27,526. Direct execution agreed with
the independent reference throughout. The checks cover finite histories
with fixed rows and valid nonnegative edit positions.

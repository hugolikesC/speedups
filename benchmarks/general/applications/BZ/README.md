# Delivery crate rack planning

A delivery depot revises the order in which vans use its loading bays.
Each departing van takes reusable crates. Each return puts crates back
on the racks. The planner needs to know how many crates to have on hand
at opening and how much rack space each size will require. Moving a
departure ahead of a return can change both figures even if the daily
totals stay fixed.

## Record and result

One visit occupies three bytes in small, medium and large order. Each
byte is a signed two's complement change from −128 to 127. A positive
value adds stock. The first byte of a snapshot always describes small
crates. Bytes present in a partial last visit count immediately. The
calculation accepts arbitrary bytes, including mixed signs.

The answer contains the byte length followed by one tuple per size in
record order. Each tuple gives the net change, lowest running balance and
highest running balance, including the starting balance of zero. If the
extremes are low and high, opening with −low crates avoids a shortage.
At that opening stock, the rack needs high − low slots.

For example, three visits with changes (5, −3, 1), (−7, 4, 0) and
(4, −1, −2) give the following answer.

```
(9, (2, -2, 5), (0, -3, 1), (-1, -1, 1))
```

Small crates require two at opening and seven slots. Moving the second
visit to the front raises those requirements to seven and nine.

## Combining fragments

`scan` computes the three independent running balances. A fragment treats
its first byte as position zero. To append another fragment, `merge`
rotates the second fragment's three tuples according to the first
fragment's length modulo three. For each size, add the first net change to both
extremes of the second fragment before taking the combined minimum and
maximum. Net changes add. This gives exactly the balances of concatenation,
including at splits inside a visit, so any grouping gives the same answer.

## Snapshots and manual implementation

Each seed models 32 half-hour waves with 24 to 32 visits per wave.
Dispatches are more common early and returns late. Each of 39 to 51
revisions moves one to four visits, usually within 32 positions.
Occasionally a van's quantities change. Each request contains the whole
schedule without edit positions.

`special()` creates a fresh planner. Its `apply(data)` method retains
blocks of 64 visits and a binary tree of summaries. It compares every
block with the corresponding bytes of the new schedule. It scans changed
blocks and combines affected siblings once per level. Propagation stops
where a summary stays equal. A length change rebuilds the tree.

Checking unchanged bytes still takes linear work. Storage is linear in
the current snapshot size. Widespread moves can require a complete
rescan plus tree maintenance. The model assumes interchangeable crates
within each size and the given visit order. It does not assign bay times.

Run `python3 -B check.py` with Python 3.10 or later for both seeds,
independent balance checks, arbitrary binary splits, empty input,
interleaved planners and saved replies.

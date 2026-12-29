# Reuse after the first conversion

Suppose a warehouse packs ten units per carton and prints a label for the
number of cartons. Quantities 1, 10, 11 and 7 require 1, 1, 2 and 1 cartons.
All four inputs differ. The second label repeats the first immediately.
The fourth returns to the first label after a different order.

`run(prepare, finish, items)` prepares each input in order. It either calls
`finish` or reuses a completed answer before preparing the next input.
Both functions must be pure and deterministic, with immutable values.

## Two saved values before a table

The algorithm keeps the latest eligible intermediate and one earlier
sample, each paired with its answer. An immediate repeat takes the latest
answer. If the sample returns after a different eligible value, the two
saved entries start a dictionary. Further misses add entries as needed.
The latest answer still handles consecutive repeats without a lookup.

Initially the sample is the first eligible key. If it does not return,
the next new key after 16 positions replaces it. The interval doubles up
to 4096 positions. Moving the sample lets a periodic region start after a
unique prefix. Longer intervals give longer cycles a chance to return.
Repeats outside the saved pair may be recomputed before the table starts.

The dictionary holds at most 4096 distinct keys. A miss at capacity drops
the table and restarts observation with that new key. Only the output list
and returned tuple grow with the full job. No entries survive the call.

## Boundaries

Only exact integers, strings and bytes can start a table. Changing between
those types discards the old entries before any comparison across types.
Other values pass directly to `finish`, including booleans, subclasses and
unhashable objects. Membership uses equality within a single type, so hash
collisions are safe. Answers are never tested for truth or equality.
Callback errors propagate, with `StopIteration` converted to `RuntimeError`.

Every input still pays for preparation. Cheap finishing steps, frequent
type changes, mostly unique intermediates and cycles too large to retain
can leave little benefit for the bookkeeping.

Run `python3 -B -S -bb check.py` for the carton example, periodic and
changing streams, table replacement, hostile objects and error ordering.

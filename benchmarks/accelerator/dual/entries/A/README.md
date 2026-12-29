# Reusing a second step in an ordered map

Suppose a warehouse numbers bins from zero and puts ten bins in each
row. Preparing a bin number divides it by ten and rounds down. The next
step formats the row label. Bins 11, 19, 23, 12 and 22 need the labels
Row 1, Row 1, Row 2, Row 1 and Row 2. The distinct bin numbers lead to
only two calls to the formatter here.

Call `run(prepare, finish, items)` with pure deterministic functions and
a tuple of immutable values. The loop prepares every input in order.
It resolves each answer before preparing the next item. No answers
survive in the implementation after the call returns.

The loop remembers the last eligible intermediate and one earlier
sample. Adjacent matches reuse an output position immediately.
The sample stays in place for progressively longer intervals counted
in changes of eligible value. This lets the loop detect a recurring
value after other values have intervened. A separated match seeds a
dictionary index with the sample and the most recent different key.

Only exact integers, strings and bytes qualify. Each type has its own
dictionary, so even text and bytes with the same hash never meet in
an equality check. Other intermediates go straight to `finish`.
Dictionaries store output positions, which allows any answer, including
`None` or an unhashable object. A callback raising `KeyError` propagates
normally. A callback raising `StopIteration` becomes a `RuntimeError`.

The index holds at most 4,096 keys across all types. On the next new
key the loop completes its answer and returns to sampling. The output
list and tuple require linear space. Reuse can help when the second
step is expensive. Sampling can miss repeats, one accidental match can
trigger unnecessary indexing, and cheap functions may cost less than
the extra checking. Repeated raw inputs still pay for preparation.

Run `python3 -B -S -bb check.py` to exercise ordering, type separation,
collisions, capacity resets, hostile objects and callback failures.

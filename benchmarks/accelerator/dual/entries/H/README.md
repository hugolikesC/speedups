# Build a second lookup table when an intermediate value returns

`run(prepare, finish, items)` returns an ordered tuple for two pure, deterministic
callbacks and an exact input tuple. All values must be immutable. A dispatch
ticket such as `north/14` yields a zone, then a loading bay and a label.
The six tickets in `dispatch()` give north, north, east, north, east, east.
Tickets three and five are identical. Five calls to `prepare` and two to
`finish` produce all six answers.

An exact input match can skip both calls. Each index maps keys to positions
in the answer list. While space remains, `setdefault` records the current
position on a miss. Execution advances only after that answer is complete.
This works for false or unhashable results. Building the final tuple copies
one reference per position.

For newly prepared values, keep the last eligible value and one older value.
A run of equal values reuses the last answer. The first change saves the
displaced value as a checkpoint. The gap between replacements doubles from
4 to 4,096 changes, counting only changes between eligible values. A return
to the checkpoint creates a second index seeded with both answers. In the
ticket example the return to north captures north and east. Until then,
the prepared values need no hashing. A repeat that misses both slots costs
another finish call.

Only exact `int`, `str` and `bytes` qualify, with separate tables for each
type. Everything else bypasses reuse at that stage. Each stage shares 4,096
slots across its tables and switches to read-only lookups when full. A miss
at least 64 input positions after filling or the most recent hit, whichever
is later, restarts that stage. Large keys can still consume substantial
memory. Hash collisions and cheap callbacks with little reuse can make
direct evaluation preferable.

Callback errors propagate in order. A callback raising `StopIteration` causes
a `RuntimeError` with the original exception as its cause. Run
`python3 -B -S -bb check.py` on CPython 3.10 or later for the worked example,
mixed and hostile types, colliding integers, cache boundaries and error paths.

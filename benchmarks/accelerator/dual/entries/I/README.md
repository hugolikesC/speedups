# Reusing a second stage on the first batch

`run(prepare, finish, items)` returns a tuple in input order. For example,
distinct shelf codes `east/05`, `east/07`, `west/02` and `east/11` can
yield the aisle names east, east, west and east. The first repeat can
reuse a single saved position. The final east can reuse that position
through a dictionary after west intervenes.

## How it works

Every item goes through `prepare`. The algorithm initially observes up
to 16 intermediate values as it produces replies. It saves the last
eligible key and its output position. Only a different eligible key
can trigger allocation of a dictionary. The dictionary maps keys to
positions in the output list, so even `None` and `False` are ordinary
results. A dictionary hit raises the entry budget from 128 to 4,096.
On a miss at capacity, all tables are cleared and the smaller budget
applies again.

A window with more than one hit leads to 64 observations next. One hit
keeps the next window short. With no hits, the code runs both stages
directly for a stretch before observing again. These stretches grow to
at most 256 items. This limits work spent checking distinct values.

If the intermediate becomes constant at an eligible value, at most
257 calls to `finish` are needed for that run. If it starts during a
direct stretch, at most 256 direct calls precede the first observation.
Otherwise the first observation can be followed by at most one direct
stretch before another observation hits. Further consecutive hits
prevent new gaps.

## Correctness and tradeoffs

Callbacks must be pure and deterministic on immutable values. Only
exact integers, strings and bytes are eligible. Type identity guards
the last-key comparison. Separate dictionaries prevent comparisons
between text and bytes and share a single entry budget. All other
intermediates go straight to `finish`. Raw items are never used as keys.

Each reply is resolved before the next call to `prepare`. A callback
`StopIteration` becomes a `RuntimeError` with the original cause.
All other errors propagate, including `KeyError` from either stage.

The output uses linear space. Apart from bounded tables, direct
stretches use a temporary slice of at most 256 references. Sparse
repeats can fall inside gaps or disappear on eviction. Hashing,
comparisons and bookkeeping may outweigh cheap transformations.
Repeated raw items still pay for preparation.

Run `python3 -B -S -bb check.py` for ordered error checks, mixed and
hostile values, collisions, capacity rollover and changing traffic.

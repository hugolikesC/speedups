# Reuse a second stage across distinct inputs

Two dispatch slips, `01/red_tile` and `03/red_tile`, refer to the same
label. The first stage removes the slip number. The second turns
`red_tile` into `Red Tile`. When many slips share a label, a lookup can
replace repeated formatting even if every slip is new.

`run(prepare, finish, items)` calls `prepare` once per position. It
resolves that position's final result before requesting the next input.
The callbacks must be pure, and equal keys of one exact supported type
must have interchangeable immutable answers. Nothing survives the job.

## Checking keys

A run of the same intermediate type needs one type identity check to
keep using its current table. An exact integer, string or byte string
gets a separate dictionary for its type. This keeps text and bytes
apart under strict byte warnings. A different type selects another
table or takes the direct path. Booleans, subclasses and arbitrary
objects never enter the dictionaries. The raw inputs and final answers
do not participate in lookups.

A hit retrieves the answer itself, including `False` or `None`. Only the
dictionary read catches `KeyError`. Callback errors propagate, with
`StopIteration` converted to `RuntimeError`. Direct spans check their
output length immediately because a map can otherwise stop early and
hide the exception.

## When lookup costs matter

Fewer than eight items use nested maps. For longer jobs, the loop tracks
misses and counts unsupported keys as misses. If the next 16 misses cover
just 16 positions, it processes a span directly. Spans start at 32 items
and double up to 256 when checked groups continue to have no hits.
A group containing a hit resets the span. Direct runs still perform the
two required operations in order. They never sample future inputs.

The tables together hold at most 4096 keys. The next distinct insertion
clears them. Storage also includes the output list and returned tuple.
Key sizes, hashing and collisions affect lookup costs. A long stretch of
new values can hide a change to repeated values during a direct span.
Cheap formatting, frequent type changes and cache eviction can all make
the bookkeeping cost more than it saves.

Run `python3 -B -S -bb check.py` with CPython 3.10 or newer.

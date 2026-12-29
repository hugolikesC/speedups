# Reuse the position of a completed result

`run(prepare, finish, items)` calls `prepare` on every item in order.
It can skip a repeated `finish` even when every input is different.
For example, parcel codes 407, 409, 201, 410, 207 and 101 belong to
bays 4, 4, 2, 4, 2 and 1. If each bay maps to ten times its number,
the output is `(40, 40, 20, 40, 20, 10)`. Only the first occurrence
of each bay requires the second call in this example.

## One dictionary operation per eligible key

During an indexed block, `setdefault` records the current output position
for a new intermediate value. A returned position equal to the current
index means the function must run. An earlier position already holds
the answer. The processor appends that answer before preparing the next
item. Only internal integer positions are compared. Results can be
`None`, `False` or objects that cannot be compared or hashed.

Exact integers, strings and bytes use separate dictionaries. A type
identity check selects the appropriate dictionary without invoking
custom equality. Separate tables also keep bytes and text apart under
strict warnings. Ordinary dictionary equality resolves hash collisions
within one type. Booleans, subclasses and every other type go directly
to `finish`. The processor never uses the raw inputs as keys.

## When new values keep arriving

Jobs shorter than four positions use nested maps. Otherwise the processor
starts by indexing up to 64 positions. After a block without a hit, it
uses nested maps for the next 64 positions, doubling this span after
successive misses up to 1024. It keeps earlier positions available when
indexing resumes. A hit cancels the next bypass. Every call contributes
to an actual output, including during these decisions.

The tables start empty and share a limit of 4096 distinct keys. If the
next indexed block could overflow the limit, all three tables are cleared
first. The result list grows with the input and is converted to a tuple.
Direct spans temporarily copy at most 1024 input references.

Short repeated regions can fall inside a bypass. An isolated repeat per
block can keep indexing active even when almost every key is new. Cheap
callbacks, long keys and hash collisions can make the extra work costly.

An explicit loop converts a callback's `StopIteration` to `RuntimeError`.
A nested map would stop early, so each direct span checks its output
length immediately. Other errors propagate, including `KeyError` from
either callback. Run `python3 -B -S -bb check.py` to check these paths.

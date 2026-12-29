# Reusing output positions in a two-stage map

A timeline displays elapsed seconds as hours and whole minutes. The
first stage drops the leftover seconds. The second formats the result.
Two distinct records at 3661 and 3718 seconds both give minute 61, so
one completed label, `1h 01m`, can serve both positions.

## One lookup on a miss

Each dictionary maps a key to its first position since indexing began
or the dictionary was cleared. The call
`setdefault(key, pos)` finds that position or records the current one.
An earlier position always holds a completed answer because the mapper
resolves each item before starting the next. An input hit skips both
calls. A hit after preparation skips only formatting. This requires pure
callbacks and immutable results.

Only exact integers, strings and bytes enter the indexes. Each type
has its own dictionary at each stage. Identity checks on types keep
user-defined equality and hashing out of the lookup, including methods
on custom metaclasses. Integers with equal hashes still get an equality
check. Text never meets bytes in a comparison. An ineligible key bypasses
its index. The other stage can still reuse an eligible key.

Lookup results are always integer positions. A final answer can be
false, unhashable or impossible to compare. A callback raising KeyError
propagates directly. StopIteration becomes RuntimeError, and a failed
call leaves no persistent index.

## Startup and limits

Fewer than 16 items take the direct path. Larger calls use windows of
up to 2048 positions. Within a window, input indexing stops after the
first 32 positions unless a hit has occurred. Intermediate indexing
continues even for entirely distinct inputs.

Each position can add at most one key per stage. Before each later
window, a stage clears its three dictionaries together if their combined
size plus the window length would exceed 4096. The two stages make this
decision independently. The output list and returned tuple take linear
space.

Cheap callbacks and distinct intermediate values can make the extra
lookups costly. Late input repeats can miss the initial check. An early
hit can also keep input indexing active through mostly distinct traffic.
Reserving room for a whole window can discard useful entries early.

Run `python3 -B -S -bb check.py` for ordered evaluation, mixed types,
cache turnover and exception checks.

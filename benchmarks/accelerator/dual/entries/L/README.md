# Reusing values inside an ordered map

Call `run(prepare, finish, items)` with pure deterministic callbacks and a
tuple. For example, the tickets `RED /4`, `blue/6` and `Red/8` describe
three orders. Stripping the suffix and normalizing case leaves two aisle
names. A longer batch can share the work of turning each repeated name
into a sign such as `Collect at Red` even when every ticket is different.

Short jobs use nested maps. For larger jobs, if the first eight inputs
have one eligible type and at most four distinct values, the first index
covers both stages. Otherwise the input streams lazily through preparation
and the index covers finishing. If whole-input reuse dries up, the routine
discards the old index and switches to prepared values. Each position is
resolved before preparation of the next one begins.

## Keeping mostly new values cheap

An indexed window starts at eight positions. One hit in eight or better
expands the window up to 256 positions. With fewer hits on prepared values,
the next stretch goes through ordinary map calls without hashing or
per-item type checks. These direct stretches grow from 96 to 1024 positions.
The next indexed window can detect a return to repetitive traffic. Every
position examined contributes its actual result.

## Correctness and limits

Separate dictionaries hold plain integers, strings and bytes. On a change
of exact type the loop selects a new dictionary or bypasses reuse entirely.
This keeps text and bytes apart even under strict comparison warnings.
Each entry points to an earlier result position, so an unhashable output,
`False` or `None` requires no special comparison. A new key at the combined
4096-key limit clears the dictionaries. Only the output accumulation grows
with the full batch length.

A direct map that ends early signals a callback StopIteration. The length
check raises RuntimeError before the next window. Explicit calls translate
the same exception, and application KeyError propagates normally.

A few repeated keys can prompt unnecessary indexing. Direct stretches
can miss repeats, and a changing working set can repeatedly fill the
tables. Hashing large values or dispatching mixed types may cost more than
a cheap finish. Pure direct evaluation remains appropriate in those cases.

Run `python3 -B -S -bb check.py` to check full results, mixed types,
colliding keys, changes of stage, capacity rollover and error order.

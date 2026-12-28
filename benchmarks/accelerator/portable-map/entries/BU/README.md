# Ordered mapping across changing bursts

Tiny calls go straight to the callback. Batches below 64 positions skip
all checks for reuse. On larger batches a single pass verifies that every
item has exactly the same built-in type, either int, str or bytes. Any
other input takes the direct path, even when the only exception is the
last item. This check uses type identity alone. Direct mapping never
compares or hashes the keys.

## Local decisions

Each block of up to 512 positions gets a fresh decision. A block equal
to its predecessor replays the preceding output. Otherwise a previously
seen first key lets the mapper copy a prefix from the current dictionary.
A missing key stops that copy, and the output length identifies the first
position still to process.

The mapper counts occurrences of the middle key in the remaining block.
If every key matches, one answer fills the entire span. If the middle key
is unique and neither end starts a repeated pair, the callback runs
directly on this portion. Otherwise a dictionary collects distinct keys
in encounter order. Missing answers are computed in that order, then
lookups restore all positions. A later burst can therefore trigger reuse
after a long stretch of unique requests. The probes never call the
callback.

The cache uses key membership, so even False and None are valid answers.
Only the dictionary lookup during prefix copying catches KeyError. A
callback error propagates. Direct use of map includes a length check
because StopIteration can otherwise end the iterator silently. An
unexpected short result or an explicit StopIteration raises RuntimeError.

## Costs and limits

The per-call dictionary holds at most 4096 keys. It is cleared before
a new group could exceed the limit. Temporary keys, slices and replay
copies cover at most one block each. The output list and final tuple
take linear space.

The type pass and the probes can cost more than direct evaluation for
cheap callbacks. Sparse duplicates can escape the middle and edge checks,
while one repeated pair can trigger hashing of many unique keys. Long
keys and hash collisions can add expense. Cache clearing can lead to
new calls for old keys. The method is intended for pure functions with
immutable answers.

Run `python3 -B -bb check.py` to check value types, order, changing
traffic, unsupported keys and callback errors.

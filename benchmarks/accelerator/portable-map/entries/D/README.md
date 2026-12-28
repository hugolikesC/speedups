# Mapping a batch with bounded reuse

`run(function, items)` returns a tuple in input order. The function must be
pure and deterministic, with immutable results. Everything needed for reuse
is built inside one call. The module imports nothing.

Short tuples go straight to `map`. Otherwise the code checks exact types
before comparing or hashing any inputs. Only a whole tuple of plain
integers, strings or bytes of one type can use shortcuts. A single boolean,
subclass or other type anywhere forces a direct call at every position.
Type checks use identity so a custom metaclass cannot imitate a built-in.

## How order is preserved

The code processes up to 2048 positions at a time. Equal consecutive blocks
share a reply. A uniform batch or block needs only tuple repetition. If a
previous table is available, a map of its lookup method can reconstruct a
reordered block. A missing key discards this attempt before any callback
has run for the block.

For a fresh block of at least 128 positions, a sample of every eighth key
can rule out building a table for that block when all sampled keys differ.
Other blocks use `dict.fromkeys` to get distinct keys in first appearance
order. If at least seven eighths of the positions are distinct, the code
uses a direct map. Otherwise it fills the table in that order and maps its
lookup method over the original positions. Membership is independent of
the stored result, so both `None` and `False` survive.

A direct map can stop early if a callback raises `StopIteration`. The code
checks its length immediately and raises `RuntimeError` for a short result.
Explicit calls translate the same exception. Other callback errors escape.

## Trade-offs

A run of unique inputs does not disable reuse in later blocks. Sampling can
miss a pattern or suggest a table for a mostly distinct block. The type
scan, hashing and output copies can outweigh savings for cheap functions.
A key that leaves the table may be evaluated again in a later block.

The previous and incoming tables together hold at most 4096 distinct input
keys. A sample contains only keys from the incoming block. Other temporary
block storage is bounded. Large batches accumulate an output list before
conversion to the final tuple.

Run `python3 -B -bb check.py` for the independent order, type, traffic and
exception checks.

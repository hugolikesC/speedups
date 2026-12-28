# One-shot map with bounded reuse

`run(function, items)` returns the results in input order as a plain tuple. Supply a tuple and a pure, deterministic function with immutable results. Equal values of one supported type must be interchangeable for that function.

A batch of at most five items goes straight to the callback. Larger batches qualify for reuse only after every item passes an exact type check against a single plain type, either `str`, `bytes` or `int`. Otherwise the callback runs once per position in order without hashing or comparing the inputs. A uniform eligible batch needs just one result.

## Local decisions

Up to 4096 items fit in one block. Longer batches use blocks of 2048 so the preceding block's table can coexist with the current one. Each block makes its own decision. A stream of fresh short labels can therefore give way to repeated long descriptions within the same call.

For blocks longer than 512, a sample combines up to 96 evenly spaced positions with the final 64. If the sample has no repeats or previous table hits, the function maps directly and drops the old table. This limits speculative hashing of fresh text. The sample never calls the function.

Otherwise a dictionary collects full keys in order of first appearance. An entirely distinct block with no previous table also takes the direct path. For grouped blocks, membership in the previous table allows reuse even of false values or `None`. New keys are evaluated in insertion order. Looking up each original position restores multiplicity and order. Dictionary equality resolves hash collisions. A short result from direct `map` signals callback `StopIteration` and raises `RuntimeError`, as does a callback that stops during grouping.

## Tradeoffs

At most 4096 different keys are held for reuse. The result needs linear space, and assembling several blocks also uses a linear list of result references. All tables expire within the call.

Repeats may escape the sample or fall outside the retained window. A few sampled duplicates may instead trigger grouping of mostly fresh keys. Type checks, text hashing and dictionary operations can cost more than inexpensive callbacks. The approach is most useful when nearby repeats avoid substantial work.

Run `python3 -B -bb check.py` with Python 3.10 or newer.

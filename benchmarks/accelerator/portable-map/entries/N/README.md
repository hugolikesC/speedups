# Reusing work as a batch changes

`run(function, items)` returns a tuple in input order. The callback must be
pure and deterministic, with immutable results. The lookup lasts for one
call. This approach targets batches where fresh labels and repeated ones
appear in different stretches.

## Why the decisions are safe

Short inputs use ordinary mapping. Before comparing or hashing any longer
input, the implementation verifies that every element has the same exact
built-in type, one of `int`, `str` or `bytes`. It compares type objects by
identity. All other batches run directly, including a long string sequence
with just one subclass instance at the end.

The processor works in blocks of 512 positions. An exact repeat of the
preceding block, or its prefix for a short final block, can copy the
corresponding answers. A single differing position prevents that shortcut.

Otherwise the processor samples adjacent pairs at an odd stride. This
can find short runs with different alignments. If the sample looks new,
it maps the block in order and saves the results at sampled positions.
No extra callback calls are needed. A fresh block can therefore avoid
hashing most long strings. An attempted lookup or table compaction can
still hash other keys.

A repeated or known sample triggers grouping. An insertion-ordered
dictionary visits distinct keys in order of first occurrence.
Only missing keys need a call. The processor then gathers every answer
in order, including `False` and `None`. Equal hashes still require equal
keys. Subsequent blocks try direct dictionary lookup first. A miss leaves
the completed prefix intact and sends the remainder back for processing.
The lookup handler never encloses a callback. A callback error propagates,
with `StopIteration` converted to `RuntimeError` by detecting a shortened
map or catching the exception during grouping.

## Costs and limits

The output takes linear space. Apart from temporary block storage, the
lookup holds at most 4,096 keys. Before a block could exceed that limit,
the processor keeps only cached keys present in the current block. At
most one block of retained keys and one of new keys can then be present.
Individual keys and results can still be large.

The type pass and block handling can cost more than a cheap conversion.
Sampling can miss repeats, a few hits can trigger unnecessary grouping,
and compaction can discard values needed later. A small repeating
vocabulary throughout the job may favor one straightforward dictionary.

Run `python3 -B -bb check.py` for order, type, exception and reuse checks.

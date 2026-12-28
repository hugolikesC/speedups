# Map short requests and recurring blocks

A display can receive a few byte codes, a long run of new codes, then a
small palette repeated in different orders. Building a dictionary for the
whole request would retain the early codes long after their last use.

The mapper calls the function directly for a single item. Before any key
comparison or hashing it checks that every input has the same exact type
and that the type is bytes, str or int. Other inputs go through ordinary
map in order. Uniform eligible requests need just one evaluation. Other
requests shorter than ten positions skip dictionary setup.

Larger requests use blocks of at most 2048 positions. An identical adjacent
block can copy the preceding answers. For a new block, a sample of distinct
keys with no overlap in the saved table suggests direct evaluation. The
next block gets its own decision.

With no table, a repetitive first 32 positions can supply a small lookup.
Only this contiguous prefix is evaluated early. If the table covers the
block, the mapper reads out the answers in order. A missing key causes it
to collect the block's keys in insertion order and evaluate only those
absent from the table. Previously computed prefix values survive this
fallback. Membership works even when an answer is None or False.

Only lookup misses are caught as KeyError. Callback failures propagate.
Since map treats StopIteration as exhaustion, the direct path checks the
result length. Both paths turn a callback's StopIteration into RuntimeError.

The previous and current key sets together contain at most 4096 distinct
keys. Block slices and temporary answers are bounded. For long requests
the output list and final tuple each need space linear in the result size.
There is no reuse across calls.

A cheap callback may cost less than the type scan and hashing. A late miss
can waste a nearly complete lookup pass, and a distinct sample can hide
repetition elsewhere in that block. Large or colliding keys can make even
a bounded table expensive. Reuse assumes deterministic, value-based
callbacks with immutable answers.

# Reusing conversions when repetition starts late

A batch of distinct inputs can turn into a small repeating set halfway
through, then return to distinct inputs. The mapper makes a fresh decision
every 2048 positions. Fewer than 16 inputs go directly through map. For
longer batches it checks the exact type of every item before using any key
operation. Only homogeneous plain integers, strings or bytes qualify.

A whole block already in the preceding index can be gathered in order with
one itemgetter call. A missing key abandons this gather before any callback
runs. Uniform blocks need one key. For other blocks of at least 256 items,
the mapper samples the two halves with different strides and includes the
last 24 positions. A sample with neither internal duplicates nor overlap
with the previous index sends this block directly through map and drops
the index. The next block gets its own chance to show repetition.

For an indexed block, dictionary insertion order gives the first occurrence
of each key. Existing answers carry forward, including None and False.
Only missing keys go through the callback, in that order. This requires
pure deterministic conversions with immutable results. A short result
from map means the callback raised StopIteration and causes a RuntimeError.

The approach can save expensive conversions across a sustained region or
a changing group of frequently used keys. Sparse repeats can evade the
sample. Distinct inputs pay for the type scan and sampling. A late miss
can waste a nearly complete gather, and cheap callbacks or frequent changes
can make the bookkeeping more expensive than direct mapping.

The old and replacement indexes each contain at most 2048 keys. Samples,
missing keys and intermediate answers are bounded by a block. Large batches
also use an output list of references while constructing the final tuple.
No lookup survives the call.

# Bounded reuse for batches with changing repetition

A print queue might start with individual job numbers and then send long
runs of identical stock labels. The start of the batch gives little
evidence about the rest. This mapper revisits the decision to cache as
the mix changes.

## Safe entry

Batches shorter than 32 items take the direct path. For longer batches,
a type check establishes that every item has the same exact built-in type
among int, str and bytes before any key comparisons or hashing. A type
mismatch or unsupported type sends the entire batch through the callback
once per position, in order. Type identity prevents a custom equality method
from making a subclass eligible.

## Handling bursts

A constant batch needs one result. Otherwise the mapper processes up to
512 items at a time. An exact repeat of the preceding block copies its
answers. For other blocks an insertion-ordered dictionary lists distinct
keys in encounter order. Missing keys require one callback each. A lookup
per position then restores duplicates and order. A one-key block just
repeats its result. Dictionary membership separates a miss from cached
values such as False and None.

If at least three quarters of a block is distinct and no key is cached,
the mapper converts it directly. For up to three subsequent blocks that
cannot be copied, it samples the edges and interior for repeats or hits.
Either signal brings back the full dictionary check. A missed burst can
cause extra calls, but the sample never supplies answers. All decisions
use input values alone.

A direct map that ends early signals a callback StopIteration because the
input tuple has a known length. The mapper raises RuntimeError before
processing another block. Calls made to fill the dictionary or handle a
constant batch translate StopIteration explicitly. Other errors propagate.

## Costs and limits

The persistent dictionary within a call holds at most 2,048 keys. When
adding a block might exceed that bound, the mapper retains only that
block's keys, copying matching results before dropping the old dictionary.
Each block adds at most 512 distinct keys. Input slices and the small
sample are temporary. The growing output list and final tuple each use
linear space. Nothing is saved for another call.

Irregular bursts can still share a small vocabulary across block boundaries.
A wide vocabulary recurring after eviction can require fresh work. For
cheap callbacks the type pass and dictionary operations may dominate.
Hash collisions can add comparisons. The block size, thresholds and sample
spacing are heuristics.

# Reuse a finished result by its position

Consider packing a list of stock counts into cartons of twelve. The rows
`blue/26`, `amber/5`, `lime/26` and `red/24` describe different products.
The first stage extracts the count. The second returns full cartons and
the remainder, giving (2, 2), (0, 5), (2, 2) and (2, 0). In a longer
batch, the two counts of 26 can share one calculation even though the
original rows differ.

## One pass

The first stage always runs in input order. Each intermediate is resolved
before the next input starts. During reuse, a dictionary maps an eligible
intermediate to the first position that produced its answer. At position
i, `setdefault` returns either i for a new key or a smaller position for
a hit. A hit copies the reference from the output list. This avoids a
second lookup on insertion and leaves every possible answer, including
None, False and unhashable objects, available without a special marker.

Only exact integers, strings and bytes enter the dictionaries. Separate
tables keep text and bytes apart even when their hashes coincide. The
last eligible type and its lookup method stay available for the next
value. All other types go directly to the second stage, without comparison
or hashing. The three tables share a limit of 4096 keys. At capacity they
serve hits with read-only lookups until the next eligible miss clears
them and starts a new table of positions.

## Balancing lookup and callback work

Up to 16 inputs take the direct path. Longer batches start with 16
positions using the dictionaries. A block with at least one hit in eight
leads to a longer block of 256 lookups. Sparse hits lead to another short
block. With no hits, nested maps handle the next 16 positions directly.
Successive misses double this interval up to 512 positions. The tables
survive these intervals, so a later block can still recognize earlier
values. No callback is invoked just to make this decision.

A direct map can stop early if a callback raises StopIteration. A length
check converts this into RuntimeError before either returning or resuming.
Explicit calls convert the same exception. Other errors propagate.

The extra work can outweigh reuse for a cheap second stage. The first
stage still pays its full cost. Direct intervals can miss a burst of
repetition, and clearing a full table can discard popular keys. Each
call owns its tables and output list. In addition to the output, storage
depends on the retained keys and a bounded slice of input references.

# Reuse inputs and intermediate values in a two-stage map

Suppose a layout engine rounds a width up to whole eight-pixel columns
and charges two grid units per column. Widths 7, 8, 9 and 7 give 2, 2,
4 and 2 units. The second width can reuse the first column count's answer.
The last width can skip both calculations. This illustrates the two kinds
of sharing. Batches shorter than 16 use direct mapping to avoid setup.

## Two lookups per stage

The input table maps a hash to one earlier position. That position refers
to both the original item and the corresponding output. The intermediate
table also stores its keys, since the original items cannot supply them
without calling the first function again. Each table has at most 2039
slots. A collision replaces one entry. A hit requires both the same exact
type and an equal value.

Each stage keeps its most recent verified table hit in a separate entry.
The next matching value can use it without hashing, even if another key
has taken the table slot. The first stage reuses the entire result. On
a miss, the second stage gets the actual prepared value and may reuse a
previous final result. All storage is local to the call.

Only exact integers, strings and bytes can become keys. Type checks
precede comparisons, including on collisions between text and bytes.
Booleans, subclasses and other objects bypass lookup at their stage.
Results are never tested for truth or compared with a sentinel.

## Responding to late repetition

The method checks reuse in windows of 16 positions. After a window with
no hits it switches temporarily to direct mapping. Consecutive windows
without hits grow that gap from 32 positions up to 256. Both tables
survive, and the method keeps a final lookup window. If only prepared
values repeat, it can omit input lookups for 96 positions while continuing
to check prepared values. These choices limit lookup work on distinct
data while giving later repetition a chance to be recognized.

Short bursts can fall entirely inside a gap. Alternating keys in the same
slot can repeatedly displace each other. Cheap callbacks may cost less
than the checks and storage, even with hits. The tables retain bounded
numbers of keys, whose individual sizes can vary.

The loop resolves each output before preparing the next item. A callback
exception aborts the job. Direct mapping can consume StopIteration as an
end signal, so every direct segment checks its output count. Both paths
report callback StopIteration as RuntimeError.

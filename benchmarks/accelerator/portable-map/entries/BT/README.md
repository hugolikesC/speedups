# Detecting repeated values late in a batch

A sequence of unique labels can turn into long runs of a few labels and
then change back. The decision to reuse work is local to each block.
Only a pure function with immutable results is suitable for this map.

Short inputs go straight through the callback. Before comparing or
hashing any keys, the longer path checks that every item has the same
exact built-in type, either int, str or bytes. All other inputs get one
call per position in order. A constant batch is verified in full before
replicating one result.

## Finding and serving a burst

In each block of up to 1,024 positions, the map samples adjacent pairs
spread across the block and includes its last 16 positions. This gives
short runs near the end a chance to trigger reuse. With distinct samples
and no sign of recent overlap, it maps the block directly. If the next
sample shares a key with that direct block's sample, the map can build a
lookup from the preceding inputs and completed outputs without calling
the function again.

A uniform block needs one value. Otherwise a known first key prompts a
bulk lookup using itemgetter. On a miss, the map visits distinct keys
in first-occurrence order, computes missing results and gathers the full
block in input order. Dictionary membership handles hash collisions and
allows both None and False as results. Only lookup errors are caught
during the attempted gather. An escaping StopIteration becomes RuntimeError
at the generator boundary. The direct path detects a shortened map result
and raises RuntimeError before accepting the block.

## Costs and limits

The result lookup starts empty on each call. Before adding a block it
either rebuilds from at most 1,024 preceding pairs or clears a table that
exceeds 1,536 entries. It therefore holds at most 2,560 keys. Extra storage
covers a preceding direct block, small samples and temporary block data.
The final output grows with input length.

The type scan and sampling cost work even on entirely unique inputs.
A sample can miss repetitions between pairs or trigger indexing for one
incidental match. A late lookup miss can repeat most of a gather. Clearing
the table can make distant repetitions require another call. Cheap
callbacks and widely changing keys can favor a direct map.

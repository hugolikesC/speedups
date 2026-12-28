# Map distinct batches directly and group repeated regions

A batch of layout labels might begin with one label per component and end
with many copies of a few styles. This method looks for repetition throughout
the batch. It never runs the callback to decide how to process the data.

Inputs shorter than 64 positions go directly to map. For longer inputs,
the function checks that every item has the same exact type and that the
type is int, str or bytes. Every other input goes to map in order without
comparing or hashing its elements. A constant batch of an eligible type
can use one result after a full count confirms equality.

For each block of up to 4096 positions, the function inspects three adjacent
items every 64 positions, using a spacing of 16 in a short final block.
This can detect bursts of different lengths and repeated values in separate
windows. If every sample has distinct entries, the entire input goes through
a single map without copying blocks or allocating an output list.

At the first repeated sample, the function processes the earlier blocks
in order. Each block with a repeated sample gets its own dictionary. If
the number of distinct keys exceeds three quarters of the block length,
the block uses direct mapping. Otherwise dictionary insertion
order gives the first occurrence of each value. The function maps those
keys and fills in the results, then looks up each original position.
Normal dictionary equality resolves hash collisions. False and None are
ordinary results. A shorter than expected map output means a callback
raised StopIteration, which causes a RuntimeError.

Reuse assumes a pure function returning immutable results. It can save
work when repeated calls are expensive. Sparse windows can miss a pattern,
and a few duplicates can trigger an unnecessary dictionary build. Repeats
across blocks may be evaluated again. Type checks, hashing and gathering
can outweigh savings for cheap callbacks.

Each lookup holds at most 4096 distinct keys and expires within its block.
Samples and temporary block tuples are bounded. A multi-block job with a
repeated sample builds a list of output references before forming the
final tuple. No state is shared between calls.

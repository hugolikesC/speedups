# Bounded reuse across changing regions

Short inputs go directly through map. Before considering reuse on a longer
batch, the function checks that every position has the same exact built-in
type, either int, str or bytes. If that test fails it calls the function in
order at every position. This avoids hashing or comparing unsupported items,
including a subclass or a boolean at the very end.

The remaining work proceeds in blocks of up to 2048 positions. A full
lookup hit supplies the block without callbacks. After a miss, a sample
from both ends and the interior estimates repetition and overlap with
cached keys. When most keys appear new, the block runs directly and leaves
the existing table intact. A run of unique requests can therefore separate
two uses of the same small working set.

Two consecutive blocks can each contain distinct keys but share many of
them. If their samples overlap sufficiently, the second block can build
an index from the first block's input and completed output. This defers
indexing until there is evidence of reuse. Samples only guide the choice
of method. All reused answers require exact key equality.

A replacement table follows first occurrence order. Each missing key gets
one call, and expanding the table restores all positions. Presence tests
work even for None and False results. Callback errors propagate. Direct
mapping checks its length because map can interpret StopIteration as early
exhaustion. Both paths report that case as RuntimeError.

The old and replacement tables each hold at most 2048 distinct keys.
Other temporary storage is bounded by block size apart from output
assembly, which can hold both a list and the final tuple of references.
No state survives the job. Cheap functions may cost less than the type
scan and sampling. A repetitive edge can trigger unnecessary indexing,
and a stride can miss interior repeats. A late lookup miss may require
another pass over a block, with no extra calls during the failed lookup.

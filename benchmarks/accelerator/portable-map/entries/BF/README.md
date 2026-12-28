# Group repeated values one block at a time

Short inputs go straight through the callback. For larger inputs the map checks the exact type of every item before comparing or hashing any keys. Only homogeneous plain integers, strings and bytes qualify. Type identity keeps booleans, subclasses and objects with custom comparison methods on the direct path. A constant batch needs one answer.

An ordered dictionary groups each block by first occurrence. For example, a run of byte labels can repeat the same small alphabet after a long stretch of unrelated labels. Each missing key receives one calculation in order. A lookup by position restores duplicates, including results such as false and null values. If the previous table covers a whole block, the lookup alone supplies the result. A failed lookup invokes no callback, so the fallback can safely process the block from the start.

For an entirely distinct block disjoint from the active table, direct mapping already gives the answers in dictionary order. The map defers pairing keys with results until an endpoint of the next block matches. Otherwise it discards the table. This rule can miss overlap in the middle but never justifies a hit on its own.

At most 4096 keys occupy the lookup tables. Small jobs use a single table. Longer jobs use blocks of 2048 positions so the previous and current tables can coexist. Temporary block tuples have bounded length. Output assembly needs linear space. Tables last only for the call.

The type pass, grouping and gathers can outweigh savings for cheap callbacks. Shifting sets of labels can evict useful keys, and hash collisions can add comparison work. An early end of a direct map signals callback exhaustion because the input length is known. Both paths report callback StopIteration as RuntimeError.

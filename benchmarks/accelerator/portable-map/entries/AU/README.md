# Mapping a batch with two small tables

`run(function, items)` returns one immutable result per input position in a plain tuple. The function must give the same result for equal values of the same exact supported type.

Batches shorter than 32 use ordinary mapping. Before comparing or hashing any keys, the reusable path checks that the entire tuple consists of just one exact type among strings, integers and bytes. It tests type identity, so even a custom type with a hostile equality method cannot interfere. Mixed or unsupported inputs always get one call per position in order. Direct mapping checks its output length because a callback raising `StopIteration` can otherwise look like the end of the input. Both paths report that error as `RuntimeError`.

Each group of up to 2,048 positions gets its own decision. An exact repeat of the preceding group reuses that whole result. A constant group needs at most one calculation. Other groups first try an ordered lookup in the previous table. If a key is missing, a sample from the prefix and across the group can suggest direct mapping. This choice expires at the group boundary, so a long stretch of unique keys cannot rule out later reuse.

When reuse looks useful, `dict.fromkeys` collects distinct keys in first-occurrence order. With no prior table and at least three quarters distinct, the group uses direct mapping. Otherwise each key gets its previous result if available or one fresh evaluation. An ordered lookup restores duplicates. Dictionaries resolve hash collisions by key equality. A private missing marker keeps false and null results valid.

At most two tables coexist, covering at most 4,096 distinct keys. Slices, samples and the previous group reply take bounded extra space alongside the output. No table survives the call. The full type check and key operations can dominate cheap callbacks. Sampling can miss a repeating pattern, and values that recur after eviction may need fresh calculations.

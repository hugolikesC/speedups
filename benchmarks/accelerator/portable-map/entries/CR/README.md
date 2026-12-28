# Bounded reuse with deferred indexing

For a pure calculation, a run of distinct inputs can still be useful if the next batch revisits them. Imagine pricing a catalog of parts, followed by repeated requests for a small selection. This map keeps enough information to use the prices already computed without maintaining an index of the whole catalog.

Inputs shorter than 16 go directly to the callback. Before any reuse, the function checks that every item has the same exact type and that the type is int, str or bytes. Other inputs use ordinary map with no key operations. A short map result means the callback raised StopIteration, which the function reports as RuntimeError.

Up to 4096 eligible items fit in one dictionary. Its insertion order gives the first occurrence of each key. If all items are distinct, the callback runs directly. Otherwise a lookup for each original position restores duplicates and order.

Larger jobs use blocks of 2048. When all keys in a block are distinct and absent from the preceding dictionary, direct mapping produces the output. The dictionary keeps just the keys in arrival order. The corresponding answers occupy a contiguous slice of the output. If the next block overlaps, pairing these keys with that slice restores the lookup without repeating any calls. Disjoint traffic can discard the keys instead.

Once populated, the lookup can supply a whole block directly. If a key is absent, the function discards only the partial lookup output. No callbacks ran during that attempt. It then fills the new dictionary in first-occurrence order, carrying over available answers. Key membership determines a hit even when the value is None or False. Callback exceptions occur outside the lookup miss handler.

At most two block dictionaries coexist, with at most 4096 distinct keys in total. Apart from the linear output buffer and returned tuple, temporary storage is bounded by the block size. No state survives a call. Expensive calculations with nearby repeats may benefit. Cheap callbacks and distinct traffic still pay for type checks and grouping. A miss late in a block repeats lookup work, and keys evicted between blocks may require another calculation.

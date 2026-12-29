# Finding repeated work inside a two-stage map

Consider a print shop that packs 12 programs per carton. The two order lines `A/17` and `B/17` have different destinations. Parsing either yields 17 copies, so both need the same answer of two cartons. The mapper can reuse the second calculation even if no full order ever repeats.

## Choosing where to reuse

Batches shorter than 16 items use direct mapping. Longer ones start with groups of 32, 64 and 128 items, then alternate between 256 and 257. The shift helps avoid sampling the same part of a periodic stream. Each group starts by resolving up to eight actual positions through two dictionaries. Both store final answers, one by original input and one by prepared value.

Two hits at a stage qualify it for the rest of that group. If both qualify, an input hit counts twice because it skips both callbacks. The selected dictionary can learn new keys as it goes. With neither stage selected, the remaining items go through nested built-in maps. The next group makes a fresh choice using the retained answers.

A probe can miss a pattern or overstate how often it repeats. The choice affects work alone. Short recurring stretches may pass between probes, and probing and maintaining dictionaries can cost more than inexpensive callbacks.

## Exactness and bounds

Each dictionary accepts one exact type at a time, chosen from plain integers, strings and bytes. A change to another eligible type during the probe clears that dictionary and resets its hit count. A key of the wrong type in the rest of a group bypasses lookup. This keeps text separate from bytes and prevents numeric aliases or hostile subclasses from participating. Dictionary lookup handles collisions, and a private missing marker allows results such as `False` and `None`.

Every position resolves before the next `prepare` call. Lookup uses `dict.get`, so a callback `KeyError` propagates. An explicit `StopIteration` becomes `RuntimeError`. Built-in maps can consume `StopIteration` as exhaustion, so the mapper checks the number of replies before proceeding to another group.

The dictionaries start empty on every call. Each clears before a group that could take it above 4,096 keys. Temporary slices contain at most one group. The reply needs space proportional to the number of positions, and the key limit places no byte bound on individual values.

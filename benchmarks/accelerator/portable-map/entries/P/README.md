# A first-batch map that checks each region

`run(function, items)` produces the ordered tuple of results from a pure function with immutable outputs. It keeps no state between calls.

Batches shorter than 64 take the ordinary map path. For longer batches a single pass must establish that every item has the same exact built-in type, either int, str or bytes, before any input comparisons or hashing. Type identity also handles classes with custom equality. Mixed or unsupported batches call the function once per position in order.

## Decisions inside a batch

Each block of up to 512 items gets a fresh decision. A run of unique labels at the start therefore leaves later blocks eligible for reuse.

* A block matching the preceding block or its prefix can replay the corresponding results. Constant blocks and short repeating patterns require exact checks. Equality of the two shifted slices proves every position repeats the initial pattern, even with a partial last copy.
* The remaining blocks sample adjacent pairs at intervals to catch both short runs and scattered repeats. If the sample contains long text or bytes, three sample values are checked for repetition by equality. This avoids hashing long strings just to decide whether to build a lookup.
* A positive hint enables a dictionary shared within this call. An attempted lookup of the whole block runs no callbacks. On a miss, new keys are evaluated in first-occurrence order and results are gathered in position order. A missing key is distinct from a stored false or null value.

Sampling can change the work performed. Only exact matches permit skipping calls. A block sent through ordinary map may evaluate a previously seen key again. An incomplete map signals a callback that raised StopIteration, which becomes RuntimeError. Other callback failures propagate.

The dictionary clears before an insertion batch could exceed 4,096 keys. Scratch tables and slices cover at most one block at a time, alongside the preceding block, the growing output and its final tuple. Type checks and sampling add work for cheap functions. Misleading samples, long common prefixes, hash collisions and repeated eviction can erase the benefit of reuse.

Run `python3 -B -bb check.py` to check changing workloads, exact order and types, mixed and hostile inputs, errors and isolation across calls.

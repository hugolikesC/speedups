# Reusing map results across adjacent blocks

A library import can begin with distinct labels and later repeat them in a different order. The first pass over a distinct block already computed the answers. If the next block overlaps, pairing the earlier input slice with its output slice recovers those answers without another callback. This also handles a shift from unique to repetitive traffic partway through a job.

Inputs shorter than 16 take the direct path. Otherwise a complete type check precedes all comparisons and hashing. Only uniform exact integers, strings or bytes qualify for reuse. Everything else goes through an ordinary map in input order.

The algorithm processes up to 2048 items at a time. Equal adjacent blocks copy the preceding answers. On other blocks, a populated table supplies results up to the first missing key. A dictionary collects the remaining keys in order of first appearance. Distinct blocks with no overlap go through the direct path. For repeated or shared keys, only missing values invoke the callback. Every position then gets its result, including false values and None. A direct map that ends early and an explicit callback that raises StopIteration both cause RuntimeError.

The table holds at most 2048 keys, with at most 2048 more in the current block's temporary dictionary. When a new key needs room, the table keeps only entries used by the current block. They and the missing keys must fit because the block itself fits. Consequently the next block can always reuse its immediate predecessor's answers, either from the table or by recovering a direct block. Older answers may be computed again. The output list and final tuple take space proportional to the input length. No table survives the call.

Repeated expensive conversions can repay the initial scan and grouping. Cheap callbacks on distinct inputs still pay for that work. Long gaps between repeats, changing sets of keys, frequent hash collisions and a single late miss in an otherwise cached block can also reduce the benefit.

# Reconstruct repeated blocks of a first batch

Short tuples go through an ordinary map. Before comparing or hashing any keys in a longer tuple, the mapper checks every input type by identity. Only a single exact type among bytes, str and int permits sharing. Mixed batches and subclasses go directly to the callback in order.

The mapper examines blocks of up to 1,024 positions independently. A unique opening region cannot disable reuse later. An exact repeat of the preceding block reuses its answer. If the first key is cached, operator.itemgetter tries to gather the whole block in order. A missing key abandons that gather before any callbacks run.

A second occurrence of the first key suggests a period. The mapper checks equality at every overlapping position before using it. For example, a repeating sequence of byte codes can be evaluated for one cycle, then reconstructed by tuple multiplication and a partial final cycle. If the proposed period fails, the mapper can still share individual keys. A small sample can instead send an apparently diverse block to direct evaluation. This sample never establishes equality for reuse.

A dictionary preserves first occurrence order for missing computations. A second gather places their results at every required position. Both false and absent-looking results such as None are ordinary stored values. A callback failure propagates. An early end of map is detected by length, and callback StopIteration becomes RuntimeError on both paths.

The reusable dictionary holds at most 3,072 distinct keys. The preceding block contributes at most 1,024 more. Temporary slices, samples and lists of distinct keys are bounded by the block size. Assembling the complete output also takes linear space. No state survives a call.

Type checking and slicing can dominate cheap callbacks. Sampling may miss a long cycle, and clearing a full dictionary may discard useful keys. Long byte strings and colliding integer hashes can make dictionary operations costly. Repeated values whose first recurrence is inside a longer cycle can defeat period detection without affecting correctness.

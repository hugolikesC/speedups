# A bounded map for changing batches

Short jobs go straight to Python's map. For longer jobs, a pass over the exact types establishes whether every input is a plain integer, every input is a plain string or every input is plain bytes. The pass uses identity on types so even a custom metaclass cannot trigger an equality check. All other jobs call the function once per position in order without comparing or hashing the inputs.

The evaluator revisits its choice every 1024 positions. It checks uniform blocks by counting equal values and can fill them with a single result. Otherwise it copies any known prefix with dictionary lookups until the first miss. No callback runs inside the lookup error handler.

In the remaining suffix, a spaced sample estimates whether grouping is worthwhile. Long strings and bytes get fewer probes because computing a new hash can read the whole value. If every sampled key is new and distinct, the evaluator maps the whole suffix and saves just the sampled answers for later blocks. A subsequent block can still detect a change to repetitive traffic.

When a sample shows repetition, an insertion-ordered dictionary identifies the distinct keys. Filtering out previously answered keys leaves the missing ones in first-occurrence order. The function runs only on those keys. Lookup then restores position order. Samples affect the choice of route only. Every reused result depends on exact key equality, including for colliding hashes. Each callback map checks its result length so a callback raising StopIteration becomes a RuntimeError. Other callback exceptions propagate.

The local lookup holds at most 4096 keys. When space runs out, the grouped route keeps hits used in the current block, the sparse route clears the lookup and a uniform run can displace one key. Output storage is linear in the number of positions. Other temporary storage is bounded by the block size. A key limit does not bound the byte size of long values.

Repetitive regions with expensive conversions can avoid many calls. Spaced samples can miss repetitions or overstate them in a periodic sequence. A changing working set can displace useful entries. Cheap callbacks, costly hashes and mostly distinct inputs can leave the type pass and grouping overhead unpaid.

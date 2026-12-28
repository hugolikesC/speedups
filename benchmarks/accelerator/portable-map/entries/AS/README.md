# Adjusting a map as repetition changes

A short tuple goes straight to the built-in map. For a longer tuple the first type must be exactly int, str or bytes. A pass over the types then checks identity against that type. No key comparison or hashing occurs before the whole tuple qualifies. A different type anywhere sends every position through the original function in order. This matters even when two inputs compare equal, as with 1 and True. It also avoids invoking comparisons on unfamiliar objects.

For eligible tuples the algorithm starts with 512 positions. It keeps the following decisions local to each block.

* If the first key is known, try gathering the whole block by lookup. A miss discards the partial gather before any callback runs. A complete hit doubles the next block size up to 2048.
* Otherwise examine the first 32 positions and every sixteenth remaining position. Count distinct sampled keys missing from the table. If more than seven eighths of the sample are new, map up to 512 positions directly. Retain the first 32 answers with their keys to help recognize the same vocabulary later.
* For a more repetitive sample, collect the entire block's keys in insertion order. Compute missing answers in that order and gather all positions by exact lookup. Choose 1024 positions for the next block if at least half the calls were saved, or 512 otherwise.

The sample determines only how to process a block. Every cached value comes from a real occurrence in this job. The callback must be pure, and results must be immutable. Values such as None and False need no special treatment. Each invocation processes a distinct input position, including after eviction. The built-in map can stop silently on a callback's StopIteration, so every callback batch checks its length and raises RuntimeError on truncation. Other callback exceptions propagate.

The lookup holds at most 4096 keys and clears before an insertion could exceed that limit. Temporary storage is bounded by the block size apart from the output list and returned tuple. Long repetitive stretches may save callback work even after a diverse prefix. Type inspection, sampling and gathering can dominate cheap functions. A regular stride can bias a sample, a failed gather can revisit a long prefix, and expensive key comparisons or hash collisions can erase the benefit. The block sizes and thresholds are heuristics.

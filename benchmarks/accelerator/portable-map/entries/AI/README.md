# Deferring the lookup until a region repeats

Small jobs go straight to map. From 32 items onward, a type scan checks
that the entire tuple consists of one exact built-in type among int, str
and bytes. It compares types by identity. Any other input goes through
map in order without examining key equality or hashes.

For eligible inputs, each region contributes every eighth position up to
a short consecutive tail, then the entire tail. This samples both distant
and adjacent repeats. The sample uses no callback. If more than one in
32 sampled positions repeats an earlier sample value, the algorithm builds
an ordered dictionary for that region. It uses the dictionary only if at
least a quarter of all positions in the region are duplicates.

The scan defers mapping skipped regions. If none qualify, a single map
handles the original tuple. Otherwise each pending gap runs before the
next qualifying region. A repetitive suffix can therefore trigger reuse
even after many distinct items.

Within a selected region, dictionary insertion order preserves the first
occurrence of each key. A result from the previous selected region remains
valid across intervening gaps because the callback depends only on the
input value. Membership checks distinguish missing keys from valid false
results. Bulk lookup restores the original positions and multiplicities.
A callback raising StopIteration becomes a RuntimeError, detected either
at the call or by a short map result before any later region is evaluated.

Up to 4096 items form one region. Longer jobs use regions of 2048, keeping
at most the previous and current result tables. Sample sets are temporary
and discarded before building each table. Other than output storage, all
scratch space is bounded by the region size. Nothing persists across jobs.

The thresholds are heuristics. Sparse samples can miss repeated patterns,
and a small repetitive tail can fall below the full-region threshold.
Distinct jobs still pay for type checks and sample hashing. With cheap
callbacks those costs alone can outweigh any saved calls.

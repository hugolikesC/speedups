# Reuse across two halves of a block

Constant inputs need one conversion. Other batches below 16 items use
nested maps directly.

The mapper processes blocks of up to 2,048 items. An exact replay copies
the preceding answers. For blocks of at least 128, it samples the first
32 items of each half. If both raw and prepared samples have distinct,
uncached keys, the rest goes through nested maps. Sample results retain
their original positions. Reordering requires pure, total callbacks.

Otherwise, either stage can group equal keys. The mapper caches results
for constant intermediates or when distinct misses cover at most three
quarters of the positions. Both dictionaries last one call.

Sampling can miss cycles. For 2,048 consecutive quarter-hour indices
starting at zero, the samples cover slots 0 through 31 and 64 through 95.
All 2,048 positions reach the final function despite just 96 daily slots.

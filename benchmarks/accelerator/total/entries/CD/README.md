# Expand shared answers once

For each stage, an ordered dictionary groups equal keys when at least one eighth of the positions can share work. Large batches first check both ends and a regularly spaced interior sample. Distinct samples bypass grouping. Batches below eight items use direct mapping.

When both stages group, each distinct input contributes one prepared value. Each distinct prepared value gets one final answer. These answers flow directly into the input dictionary in insertion order. Only the last lookup expands to the full output tuple. A constant stage uses tuple repetition.

This can save expensive formatting. Cheap callbacks may cost less than the extra hashing and storage, which can grow linearly. In the 4,096-item counterexample, the first and last 64 prepared keys and every 64th interior key are distinct. The other 3,906 are zero. Sampling misses every repeat and formatting runs at every position.

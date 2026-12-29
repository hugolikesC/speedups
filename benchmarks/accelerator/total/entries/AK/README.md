# Sampling before each lookup table

Tiny batches use nested maps. For larger batches, each stage checks for repeated keys separately. Above 32 keys it samples both ends and spaced pairs of neighbors in the middle. Two repeat observations trigger indexing. When all keys differ, only about three times the square root of the batch size need hashing per stage.

A dictionary preserves the first occurrence of each key. The algorithm fills its values in that order and expands results in reverse stage order. This can save expensive final conversions even if every original request differs. Samples never call either function.

The prepared tuple takes linear space. Sampling can miss repeats. If only the first two prepared keys recur at the end of a large batch, the algorithm can build a full dictionary to skip just two final calls.

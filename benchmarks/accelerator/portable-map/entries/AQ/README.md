# Carrying results between neighboring blocks

A batch can begin with unique keys and end with repeated requests. This map decides how to process each block of up to 1,024 positions while carrying a dictionary through the call. Jobs shorter than 64 positions use the built-in map directly. For longer inputs, reuse begins only after a complete type check establishes a single exact type of integer, string or bytes. All other inputs go directly to the callback in order without comparing or hashing any input.

Equal consecutive blocks can copy the previous output slice. For a block starting with a cached key, the map tries to retrieve every result. A missing key abandons this attempt before any callback has run for the block.

For other decisions the map samples both ends and every seventeenth interior position. Repeated sample values suggest building a dictionary. If at least three sampled keys also occurred in the previous direct block's sample, it indexes that block by pairing the original keys with the results already in the output. This lets a shuffled repeat benefit even when the first block contained no duplicates. A direct block of unrelated requests can pass through without displacing an earlier dictionary.

The samples only choose a strategy. Dictionary equality resolves hash collisions, insertion order preserves the first occurrence of each key, and every position receives its own ordered lookup. Presence is checked independently of the result, so false and null values work. Direct map calls check their output length because a callback raising StopIteration could otherwise truncate the output. That exception becomes RuntimeError on both paths.

The dictionary is local to one call. Space is reserved conservatively by clearing it before an insertion batch could exceed 4,096 keys. In addition to the output list and final tuple, temporary storage is bounded by a few blocks. The strategy can miss patterns between samples or discard useful entries early. Cheap callbacks, mostly unique inputs and many unequal keys with the same hash can make the type check and dictionary work a poor trade.

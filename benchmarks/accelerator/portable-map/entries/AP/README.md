# Mapping repeated regions that start between page boundaries

Small jobs go straight to a map. For longer jobs the first step checks every input type before any key comparison or hashing. Only a tuple of exact integers, strings or bytes, all of the same type, qualifies for reuse. All other jobs call the function once per position in order. Each direct map checks the number of returned values because a callback raising StopIteration would otherwise silently end the map.

## Finding an earlier region

The mapper handles up to 256 positions at a time. It records the position of every sixteenth input, keeping the latest such position for each sampled value. The first 16 values of a new page can locate a previous copy even if it started between samples. A match at offset j suggests an earlier start j places before the stored position.

Only equality of the complete slices permits copying answers. If the two slices overlap, their start positions differ by a positive distance d. Every value beyond the first d entries of the new page equals the value d places earlier. The already completed d answers therefore repeat through the rest of the page. This handles a long repeated region after a unique prefix without assuming a period in advance.

## Individual values

If the page does not match, the mapper can still use individual cached answers. To decide whether to group new inputs it samples the first 16 positions, every sixteenth position and the last. Every possible gap within a page occurs between two sampled positions. For a gap g, take the first multiple of 16 at least g, capped at the last position. Subtracting g gives a position in the first 16. A periodic page with a shorter period than its length must therefore show a repeat.

A sample hit only suggests grouping. Exact dictionary keys determine reuse. Missing values are evaluated in first occurrence order, then expanded into the original positions. A page without a sample hit can use a direct map.

## Costs and limits

The job keeps up to 1024 sampled keys and 2048 individual answers. Temporary grouping uses at most one page of additional keys. An overflowing position table is cleared, and an overflowing answer table keeps only hits from the current page before adding its misses. Output storage grows with the input length. No tables survive a call.

A common prefix can point to the wrong occurrence. The equality check then rejects it. Sparse repeats may escape sampling and evicted keys may be evaluated again. Type checks, hashing, copying and grouping can outweigh reuse for cheap callbacks or constantly changing values.

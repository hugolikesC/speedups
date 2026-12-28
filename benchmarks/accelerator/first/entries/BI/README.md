# Learn reuse from the first results

The first frame pays for its own decisions. There is no trial run. Frames shorter than 64 positions use a direct pair of maps unless the whole reply can be reused. Larger frames apply the same rule independently to item scores and to final conversions. Distinct items can produce identical scores.

## Build only on evidence

On a fresh stage, evaluate the distinct keys in the first 32 positions in order of first appearance. All of these results contribute to the answer. Eight or more repeated positions, or a prefix key seen at one of three later positions, justify trying a lookup table on the rest. Otherwise the remaining positions run directly. A constant prefix permits replication only after an exact count confirms the entire frame agrees.

For example, take a first frame of 256 positions cycling through 0 to 7 with the score equal to the remainder modulo four. The prefix supplies all eight scores and all four conversions needed for the frame. Direct per-position evaluation would call each function 256 times.

An active table computes missing entries as requests arrive. Growth measures actual misses without a counter on each hit. After the first 32 indexed requests and then every 128, a majority of cumulative misses switches the unprocessed suffix to direct evaluation. No completed work is retried. A stage also drops its table above 4096 entries at a block boundary or above twice the current frame length at frame end. A previous frame without an index can seed one later if two sampled requests recur and the old frame fits both size limits.

## Correctness and limits

All field edits take effect before evaluation. Any effective edit invalidates item reuse, even if the field was irrelevant. Post results depend only on the raw integer, so matching raw inputs remain safe across edits. Equality of ordered inputs under unchanged fields permits replay. Equal final vectors also preserve rankings. Stable descending sorting retains earlier positions on ties. The single winner is the first maximum.

With ordinary hashing and unit-cost integers, mapping takes linear work plus the callbacks. Building from a previous frame visits at most twice the current item count. An index can overshoot its limit by at most one block. Besides the returned answers, space is linear in field count and maximum frame length plus the two bounded tables. General ranking takes O(n log n) time. Integer width and hash collisions can increase costs.

A repeated prefix followed by unique data can waste a block of insertions. A distinct prefix can hide later repetition. Cheap callbacks may cost less than constructing the intermediate tuples and testing for reuse. Frequent unrelated field changes can prevent useful item reuse.

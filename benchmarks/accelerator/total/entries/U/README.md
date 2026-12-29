# Two checks for repeated keys

Small batches use direct composition. For larger ones, a sample near the square root of the batch size covers the beginning, middle and end. Two duplicate occurrences trigger a full distinct count. If grouping saves at least an eighth of the calls, each distinct key is prepared once.

The second check uses actual prepared values from a prefix. A sparse prefix streams through finish along with the remaining iterator. Otherwise the same grouping rule applies. Each dictionary restores results in position order, including false values. Storage is at most linear and local to one call.

Distinct records can share an expensive formatting step. Cheap callbacks may cost less than sampling. For 4,096 distinct records yielding 128 distinct keys followed by 3,968 copies of another key, the prefix misses every repeat and finish runs 4,096 times.

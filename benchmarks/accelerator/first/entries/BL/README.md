# Delay the lookup table until a score repeats

Each job starts with empty state. The first frame uses only its own inputs.
There is no training pass. Two independent stages can share work. One maps
an item to its final answer. The other maps a raw score to its final answer,
so even completely new items can avoid postprocessing.

For example, one check uses three disjoint runs of 192 consecutive integers
and reverses the middle run. With the score equal to the remainder modulo
eight, the first frame has eight distinct scores. The algorithm calls the
post function eight times in that frame and uses the resulting table for
both later frames. The direct loop would call it at all 576 positions.
These counts follow from the input and the branches taken by the algorithm.
They do not measure the cost of the lookups.

## Deciding when to build an index

Each stage saves its last input and output tuples. Equal inputs can replay
the entire result. Otherwise, for 16 through 4096 entries, the stage probes
the middle key. A match in the previous tuple can justify indexing that
tuple and its saved answers, even if the previous pass had no repetitions.
The search skips a previous tuple longer than four times the current one
or longer than 4096. Within a fresh batch, the middle key appearing twice
suggests grouping. A constant batch needs just one calculation.

With an existing table, a hit at the start, middle or end prompts a full
lookup attempt. After a miss, the stage counts distinct missing keys.
It switches back to direct evaluation if grouping would save fewer than
a quarter of the calls. Otherwise it computes each missing result once
and gathers answers in the original order. No callback runs to make a
prediction. A failed lookup can repeat dictionary work.

## Exactness and limits

An effective field change discards all item results before the next
request, even on an empty frame. The score function sees the current
fields on every fresh call. The post function depends only on its integer
argument, so those entries survive changes. Both tables use exact integer
keys. Ranking can reuse an equal final vector. Otherwise the first maximum,
successive positions tied for maximum or a stable descending sort give
earlier positions priority.

Apart from integer and callback costs, a frame of n positions takes expected
linear work under ordinary hashing, plus edits and up to O(n log n) for
sorting. Besides fields and replies, storage is linear in the largest frame
plus two retained tables of at most 4096 entries each. A table can temporarily
grow by one batch before being dropped. Larger batches bypass indexing.

The middle key can be unique while every other key repeats. Conversely,
a single common key can cause unnecessary indexing. Mostly distinct scores,
very cheap callbacks, integer hash collisions and frequent unrelated edits
can make direct evaluation preferable. The thresholds are heuristics.

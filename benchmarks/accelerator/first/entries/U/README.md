# First-use sharing for mostly new inputs

A stream of new item IDs can still yield the same few scores. The two stages make separate decisions about reuse. Every score observed for a decision is already part of the requested calculation.

## Choosing where to share

The loop handles up to 2,048 positions at a time. It checks the first 32 keys, or 64 for blocks of at least 512. Two repeated occurrences in that prefix suggest grouping the block. Finding both end keys in the saved table also suggests reuse. Otherwise the loop skips building a table of all distinct keys. Whole frames shorter than 12 positions go directly through both callbacks.

When grouping source keys, the loop evaluates each missing key once. It applies the same test to the resulting raw scores, so the second stage can share work even for entirely distinct inputs. Dictionary lookups expand shared answers back into position order. A sample only selects a method. Every hit requires exact integer equality.

The first effective field edit commits the whole batch and clears all saved source answers before evaluation. This conservative rule also covers conditional reads. An unchanged sequence can replay its previous reply when the fields are unchanged. Raw score projections survive edits because their only input is the raw integer. Each table is local to the job and clears after a block if it exceeds 2,048 entries.

## Exact ranking

For a small requested count k in a block of at least 256 positions, the loop ranks a prefix of at least 64 positions. Its kth score is a lower bound on the eventual kth score. Every later position at or below it already loses to k earlier positions. The loop filters the tail with that strict comparison and stably sorts the prefix winners and surviving tail in descending score order. Equal scores retain increasing positions. A single winner uses the first maximum. Larger requests use a full stable sort.

Across blocks only local winners can qualify. The merge compares score and negative absolute position, trimming to k whenever the pool reaches at least twice k. Each trim after the first requires at least k new candidates.

## Costs and limits

With ordinary integer hashing, mapping costs expected linear work plus callbacks. Ranking can still cost O(n log n) for n positions. Beyond the input and replies, storage covers the fields, a constant number of blocks and O(k) ranking entries. Large integers increase comparison and storage costs.

A unique prefix can hide a repetitive tail. A repetitive prefix followed by fresh keys can build two unhelpful tables. Changing one irrelevant field can discard useful source answers. A rising sequence can pass every tail position through the ranking filter. None of these cases changes the result.

The standalone check compares complete replies with fresh evaluation and full sorting, including empty edits, branch switches, ties, large signed integers, cache turnover and winners spanning blocks.

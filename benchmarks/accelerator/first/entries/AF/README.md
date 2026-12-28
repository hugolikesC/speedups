# Choosing which stage to cache on the first batch

The planner looks for duplicates among the first 32 keys. For a longer batch with a distinct prefix it can also count occurrences of the first key to catch a repeating cycle. A pair of hits in the current table or the preceding batch can reveal reuse after a shuffle. These observations only decide whether to build or consult a dictionary. Every hit requires equality of the complete integer key.

When keys repeat, the first dictionary maps each key to its final answer. With 64 alternating copies of two keys in a fresh job, each callback runs twice. When keys look distinct, the planner instead buffers up to 32 actual scores in batches of at least 32, then feeds them and the remaining scores through the second stage. If 64 distinct keys yield scores cycling through four values, this takes 64 score calls and four post calls. No sample needs to be scored again.

## Correctness

A watched cache miss records the source key under each field read. A change to one of those fields removes the entry before evaluation. Otherwise determinism preserves every read and branch. Older subscriptions may cause harmless extra removals. Broad edits discard the table. When the read budget runs out, or answers are copied from an unchanged field state without read records, the next effective edit discards the whole source table. The post table depends only on raw integers.

Equal requests with unchanged fields can replay their replies. Equal final vectors can reuse the preceding ranking even if keys changed. For small k, enough ties at the maximum let a forward scan select the earliest k positions. Otherwise a stable descending sort preserves tie order.

## Costs and limitations

Each dictionary clears on a miss at 4096 entries. The reverse index records at most 8192 reads between resets. One previous batch and its scores are retained for reuse only up to 4096 positions. Temporary vectors and sorting need linear space in batch length, in addition to fields and all returned replies. Integer sizes affect storage and comparisons.

With ordinary hash costs, sampling, expansion and maximum selection take at most linear work per batch. Sorting takes O(n log n). Edits also pay for the changed fields, affected subscriptions and discarded entries. A repetitive prefix followed by unique keys can waste setup. A distinct prefix can conceal a repetitive tail. Frequent edits, very cheap callbacks or repeated table overflow can favor direct evaluation. No state survives the job as a cache.

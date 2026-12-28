# Build an index from the previous answer

A new job can start with two ordinary maps. A short single batch goes
straight through them. For a longer stream, the processor keeps the last
request and its answer. Repeated requests under unchanged observations can
reuse the whole reply, including a ranking.

## When to index

For batches of 24 to 4096 positions without an active index, inspect up to
48 leading items. If consecutive prefixes overlap, check how many distinct
keys in the new prefix occur anywhere in the previous batch. At least one
quarter is enough to build a dictionary by pairing previous items with
their already computed final values. This also works for ranked jobs
because the processor retains the underlying ordered values for one
eligible batch.

For example, moving one item to the end of a list of 200 distinct items
leaves most of the prefix familiar. The second request can build its index
without running either callback again. A subsequent new key runs both
stages on a miss. While the index is active, hits go directly to the final
value and the sampling stops.

Without that evidence of overlap, repeated keys within the prefix can
still justify computing each distinct item once. For a prefix of length p
with r repeated positions in a batch of length n, the tests are 6r >= p
or 2rn >= p squared. The second test gives more weight to collisions when
a long batch follows. All thresholds are heuristics.

The first bulk evaluation of at least 128 keys uses its first 24 actual
scores to check for repeated inputs to the second stage. At most 16 distinct
scores enables a separate cache for that stage. The sampled scores feed
the answer directly. There are no trial callback executions.

## Why reuse is exact

The watched version copies the fields and commits all changes before the
batch. In a multi-batch job a dictionary records each field value on first
read. A change to any recorded value discards the entire source index and
disables input replay and index seeding from the previous batch. Otherwise
every prior read would give the same value. By determinism each branch
would follow the same path, including later reads. A new key can read a
previously unseen field and receives its latest value. Each score call
receives a temporary bound lookup method.

The second stage depends only on the exact raw integer, so its cache
survives changes. Ranking uses the final values in position order. A stable
descending sort keeps equal positions in ascending index order. The first
maximum suffices for one winner, and an all-tied batch takes the first k
indices. Equal complete value tuples justify equal rankings even after a
field change. All returned replies are immutable.

## Costs and limits

An index gaining more than half a batch of new keys is dropped. Otherwise
an overflow compacts it to the current batch. It holds at most 4096 keys
between batches and 8192 during a batch. Larger requests bypass the source
index. The second-stage cache clears before a 513th distinct entry. Beyond
the input and output, storage includes the fields, these bounded tables,
up to 4096 previous values and linear working space for a batch.

With typical hash costs, evaluation takes linear work in batch size plus
callbacks, edits and occasional scans of the bounded previous batch or
index. A general ranking adds a sort. Large integers and hash collisions
can make dictionary operations more expensive. Unrepresentative prefixes
can cause indexing just as requests turn cold. Disjoint prefixes can hide
a useful permutation. A change to one observed field can discard unrelated
work, and cheap callbacks can cost less than maintaining the tables.

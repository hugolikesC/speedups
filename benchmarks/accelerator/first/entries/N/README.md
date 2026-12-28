# Track field reads only when reuse looks likely

`run(score, post, k, payload)` handles one job from beginning to end. The first
frame pays for the field dictionary and any reuse it enables. All cached work
expires with the call.

## When to keep work

The processor looks one frame ahead at inputs only. An identical batch with no
effective edit can reuse a complete reply. For an edited batch, equal item
sequences or two sample keys surviving into the next sequence suggest reuse.
A large edit list discourages tracking. The probes never call a callback.

A batch with little evidence of reuse goes straight through both stages.
A duplicate among the first 16 keys can trigger evaluation by distinct key.
The same test on actual intermediate values can enable a separate cache for
`post`. This also helps when many new keys produce a small set of scores.
The post cache is independent of field changes because the only input to
`post` is its integer argument.

## Conditional reads and ties

A cache opened for an upcoming edit records which keys read each field.
Other source caches are safe only until a write. Registration happens during
a needed score call. Repeated reads add the same key to a set. There is no
prebuilt graph and no list of dependencies to maintain per key.

Changing a field consumes its set. Affected keys that are absent lose their
cache entries. Requested keys are recomputed against the complete update.
For any surviving entry, the first read that could have returned a different
value would already have marked the key. Determinism therefore preserves
the entire read path. A refreshed key registers its new reads even if the
answer stays equal. An obsolete registration on another field can cause
an extra miss later. This conservative rule avoids unlinking old paths.

With identical item order, an edit from one losing score to another strictly
below the previous kth score leaves all winners and the cutoff intact.
No position index is needed. Reaching the cutoff can win a tie at an earlier
position, so the shortcut requires both scores to be strictly lower or equal
to each other. Ranking uses a stable descending sort of position indices or
the first maximum for one winner. Full replies preserve every occurrence.

## Costs and failure cases

Under ordinary hashing, the two membership probes can scan the following
batch twice. Grouping, output gathering and field edits take linear work
in the entries processed. Each consumed subscription can be charged to a
prior field read. A fresh ranking of n positions costs up to O(n log n).
Callback work, integer size and hash collisions can increase these costs.
Storage includes the results, fields, current batch, distinct cached keys
and intermediate values, and unconsumed subscriptions. These can grow
throughout one job.

Two persistent sample keys can mask wholesale turnover. A distinct prefix
can hide later duplicates. Tiny callbacks, stale subscriptions and frequent
changes near the cutoff can all make the bookkeeping cost more than it saves.

Run `python3 -B -bb check.py` for independent full recomputation, hand cases
and seeded streams covering both arities and both output modes.

# Reuse the first pass and expire scores at the next relevant edit

A print queue may refresh many times while the order barely changes.
The first preview should do useful work immediately. Each call to
`run(score, post, k, payload)` starts empty and returns immutable replies.
Zero requests every final value. A positive k requests the first k positions
by decreasing final value, with earlier positions winning ties.

## When the inputs stay fixed

The simple path scores the first row directly. If a row has at least 16
positions and at most half the first 32 available items are distinct, it
starts a lookup table instead. Each miss computes the final value once.
An identical row under the same field values reuses the entire reply.

When the order changes, either endpoint matching the previous row is enough
to try indexing the completed pass. Pairing old items with old final values
needs no callback calls. A live table can serve further rows and fill gaps.
Two unfamiliar endpoints cause a fresh start. Any actual field change
discards the simple path's saved work before the affected row.

For 24 identical rows of 64 distinct items, this takes 64 calls to each
callback against 1,536 for direct evaluation at every position. The row
comparisons still cost up to 64 integer comparisons each. These counts
describe the example in `steady` and exclude ranking and bookkeeping.

## When a few fields keep changing

For watched inputs, at least three nonempty edit batches after the first
frame and an average batch size at most half the field count select a
different path. This heuristic uses the supplied whole job. A pass over
the edits records when each field value will next change, ignoring writes
of the same value. All writes take effect before the corresponding scores.

A score runs once per distinct item needed on a cache miss. Its reader
records the earliest end among the field versions actually read. Until
that frame, a pure callback sees the same answers in the same order,
including the answers that govern branches. A score reading no fields
remains valid throughout. Each item has at most one pending expiration.
An expired item outside the current row is dropped. Recomputing a needed
item discovers its new dependencies even when its final value stays equal.

The second example in `steady` has 32 jobs with one priority field each.
Ten single-field edits on a fixed row give 32 initial evaluations and ten
refreshes, compared with 352 evaluations in a full scan of all 11 frames.

## Retaining a ranking

On a fixed row, edits strictly below the last winner's value cannot affect
the selection. An edit touching that value from below or moving below it
is harmless if every occurrence lies after the last winner. The first
such tie check builds a set of items through that position. Other changes
that might affect winners trigger a fresh projection from the current
cache. The cache includes every intervening change to a losing item.
Equal projected values in order always imply equal winning positions.

One winner uses the first maximum. Small selections use a stable heap
selection and larger ones a stable sort. A full ranking costs at most
O(n log n) for n positions. Each projection or equality check is linear
at worst under ordinary hashing and fixed integer costs.

## Limits and checks

A shared endpoint can hide a nearly complete replacement. Two new endpoints
can hide a large unchanged middle. A single common field can invalidate
every item. Cheap callbacks and short runs can leave the table, reader
or ranking overhead unpaid. The sparse path stores field versions and
frame buckets proportional to the fields, edits and frames. Cached keys
can grow to the number of distinct items in the job. No state survives
the call.

Run `python3 -B -bb check.py` for comparison with direct evaluation and
full sorting, including tie changes, conditional reads, absent items,
large signed integers, empty batches and seeded random cases.

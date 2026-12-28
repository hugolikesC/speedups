# Share postprocessing on the first job

`run(score, post, k, payload)` handles a plain score or a score that reads
named integer fields. The payload contains initial field pairs and a tuple
of frames. Empty initial pairs select plain scoring. Each frame supplies
absolute replacements followed by its item tuple. With zero k the reply
contains every projected value. Positive k
requests positions in descending value order, with earlier ties first.
All callbacks must be pure and total and all numbers must be plain integers.

## When a projection can be skipped

Different items can produce identical intermediate scores. On a first
frame with 2,048 distinct inputs and eight repeating scores, the checked
example calls `post` eight times. Direct per-position evaluation calls it
2,048 times. If every score is equal, one projection supplies the full
reply. A ranking needs zero projections in that case because every
position ties. These are callback counts for specific cases.

The implementation looks for repetition separately in the items and
the scores. Repeated items can share one evaluation per distinct key.
Repeated scores can use a dictionary that calls `post` on a missing
integer. A direct pass just maps `post` over the scores and keeps the
two aligned tuples. If a later batch suggests overlap, it can build the
dictionary from those pairs without a second callback pass. An equal
score tuple can reuse all the projected values directly. Everything
belongs to one invocation.

For vectors longer than 48, a probe reads a prefix of length d and
every d-th position, with d near the square root of the length n.
For an exact period p between 1 and n minus d, the first multiple j
of d at least p lies below n. Both j and j minus p are sampled, so
their equality exposes the period. This also catches cycles that do
not divide the stride. A sample match only chooses an algorithm.
Reused values always require exact equality.

## Why the result stays exact

Every real field change causes fresh scoring whenever scores are
needed. This includes branch changes and changes committed in an
empty frame. Only the pure postprocessing table survives independently
of fields. An unchanged layout can reuse its previous reply if the
projected values still agree.

Groups follow the first occurrence of each key. The first maximal group
therefore supplies the earliest winner. When a unique winning group
fills a small top k, successive searches give its first k positions.
Otherwise the code expands the scores and either takes enough positions
at the maximum or uses a stable descending sort.

## Costs and limits

Probing a long vector uses O(sqrt(n)) space and expected work. Scoring,
indexing and gathering are linear in the frame length under ordinary
hashing, apart from callback costs and field edits. Searches advance
past previous matches. Sorting can add O(n log n) work. Beyond fields
and replies, storage is linear in the largest frame plus all distinct
scores admitted to the table during the job. Large integers and hash
collisions can increase costs.

Scattered duplicates can evade every probe. A repeated header can
trigger an unnecessary table. Cheap callbacks, mostly distinct scores
and changes to unrelated fields can favor a direct loop.

Run `python3 -B -bb check.py` for the direct comparisons, callback
counts, tie cases, changing reads and seeded random streams.

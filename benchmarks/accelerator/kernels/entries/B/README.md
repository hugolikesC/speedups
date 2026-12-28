# Bulk gathering across changing batch sizes

Create one stream with `kernel.make(score, post, initial, k, capacity)`.
Call `stream.apply(items, changes)` for each frame. Use `initial=None` for
a unary score or a dictionary for a score that reads fields. Both callbacks
must be pure and deterministic. All replacements take effect before the
frame, including on empty requests. With `k=None` the reply contains all
final values. Otherwise it contains the top k input positions.

## Reducing Python calls

The main optimization is a dictionary of final answers with a
`__missing__` method. On CPython, `operator.itemgetter(*items)` gathers a
whole row in a native loop. Each hit needs only a dictionary lookup. A
miss computes the score and consults a second dictionary keyed by the raw
score. Later copies of that item in the gather see the inserted answer.
Single items use an explicit one-element tuple.

An oversized request may still fit after deduplication. If its distinct
keys exceed capacity, new answers stay local to the frame. This protects
a small working set across large scans. Each bulk stage counts distinct
misses. When a batch cannot fit and at least 15 of every 16 positions are
distinct misses, `map` runs in input order without a scatter table. This
can add at most one evaluation per 16 positions at that stage. Otherwise
the bulk path evaluates just the missing keys and gathers from the filled
table when reordering is needed. Admission is independent for raw scores
and source keys.

A production runtime could use the same gather with application checks
and dependency recording in the miss handler. A short prefix probe picks
between bulk filling and lazy misses for large plain batches. The probe
only affects cost. Both paths use exact keys.

## Validity and limits

Watched misses record distinct field names and reverse links. A change
removes every answer that read the old value. Unaffected calls would see
the same replies in the same order, so their branches cannot change.
Reevaluation records fresh links even if the final value stays equal.
Transient watched results use direct field lookup and expire immediately.
Ranking breaks ties by earlier position through stable sorting, stable
heap selection or taking the first matches of a frequent maximum.

For capacity C and F fields, setup copies F values. Each cache retains at
most C keys. A fitting batch that overflows the source cache displaces
keys outside the batch. An overflowing projection cache clears. One saved
request and reply of length at most C expire on source removal. At zero
capacity only the fields carry data forward. Dependency storage can reach
C times F links.

For n positions, mapping takes expected linear work plus callbacks, edits
and links visited, assuming ordinary hashing and bounded integer costs.
Eviction can additionally visit C keys and their links. Scratch indexes,
invalidation sets and results take O(n + C) space beyond the caches and
dependency tracking. Ranking adds O(n log k) for small k above one or O(n log n)
for sorting. Cheap unique work can lose to direct evaluation because of
hashing and intermediate tuples. Broad edits can erase most reuse.

Run `python3 -B check.py`. Success is silent. The checks compare complete
replies to fresh evaluation and verify cache bounds and reverse links.

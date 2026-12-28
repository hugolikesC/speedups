# Reuse within a first job

`run(score, post, k, payload)` creates its state inside the call. Each frame
first replaces the named fields. With zero k the result contains every
transformed value in input order. Positive k requests positions in decreasing
value order, with earlier positions first on ties. Both callbacks must be
pure. All changing state must reach the score through the supplied reader.

## Deciding when to build a table

A single frame of fewer than 12 items goes straight through both functions.
For larger batches each stage looks at up to 48 actual inputs drawn from the
beginning, middle and end. Repeats or contact with an existing table can
trigger an exact count of distinct missing keys. This path gathers by key
only if recomputing misses saves at least a quarter of the calls at that
stage. A missed pattern sends the batch through ordinary mapping. Sampling
makes no callback calls. The second decision uses scores already obtained.

For example, a first batch cycling through eight keys for 192 positions
makes eight score calls and eight post calls. With 192 distinct keys and
a score of the key modulo 13 minus six, the same policy makes 192 score
calls and 13 post calls. These counts follow from the two input patterns.

An unchanged frame can reuse its whole reply. If a new order appears to
overlap a previous direct batch in the same field state, the previous
values can seed the lookup. Post results depend only on the raw integer
and remain valid across edits.

## Tracking sparse edits

Normally an effective field edit discards cached scores. A repeated batch
with sparse edits and at least three more frames can instead start recording
which keys read each field. Each changed field contributes all its readers
to a set for recomputation. A key outside that set must follow the same
branches since every value it read stayed equal. A stale subscription from
an older branch may cause extra work. New reads are recorded even if the
answer stays equal.

A different key set ends tracking. So does invalidating more than half the
keys. The latter suppresses another setup for that edit pattern while the
order stays fixed. A reorder always gathers in the new order.

For an unchanged order, changed values strictly below the old kth score
both before and after an edit cannot affect the winners. Ties take the
conservative path. Fresh ranking uses a stable sort, a bounded heap, or
successive disjoint searches for the first k maxima when enough exist.

## Costs and checks

With ordinary hashing, mapping is linear in the batch size plus callback
work and dependency maintenance. A full sort costs O(n log n). The heap
path costs O(n log(k+1)). Comparing equal tuples or gathering a fresh reply
can still cost a full pass. The tables can grow with distinct inputs across
the job. Space also includes the fields, recorded read edges, temporary
vectors and retained replies.

Cheap functions can make even small samples expensive relative to direct
mapping. Overlap at the beginning of two batches may justify building a
table that later goes unused. Repetitions outside the sample, a change of
workload just after tracking starts and frequent changes to widely read
fields can defeat the policy. Large integers and hash collisions add costs.

Run `python3 -B -bb check.py` to compare against per-position evaluation
and full sorting, including ties, changes of branch, permutations, mixed
batch sizes and deterministic randomized cases.

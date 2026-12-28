# Reusing a batch after an interruption

The input contains the whole job. An order is the exact tuple of requested
integers, including every duplicate. All indexes and answers belong to one
call. Discovery scans the supplied orders without invoking a callback.

## Fixed inputs

A plain job and a watched job with no replacements after the first frame
both have a single field state. The first frame's edits take effect before
any calculation. Each distinct order gets one answer, even when intervening
frames have unrelated requests. A one-frame job skips the order index.

Across distinct orders, the implementation considers a shared dictionary
when there are at least eight positions. If at least a third of the positions
repeat earlier keys, it fills that same dictionary with final values, one
calculation per distinct key. Otherwise it drops the dictionary and maps
directly. Both cutoffs are heuristics. Bulk lookup gathers results in the
requested order. A singleton uses an explicit tuple to keep the same shape.

In the fixed ten-frame example in check.py, 1,012 positions reduce to 452
positions in five distinct orders. Those orders contain the integers from
-50 through 59 and two larger-magnitude keys. The shared table requires 112
calls each to score and post, compared with 1,012 each for a fresh loop.
This counts callbacks only. It excludes hashing, gathering and ranking.

## Changing inputs

Replacements commit before the frame, even for an empty order. The initial
pass marks recurring orders. One-off orders use the current fields directly.
For each recurring order, a dictionary records the first value read from
each field during the whole batch. Further reads hit the dictionary. The
same key reduction rule applies within this order. On a miss the algorithm
overwrites every value in the key index before gathering again.

Each recurring order retains two slots for immutable replies and the field
values that justified them. The first version stays in one slot while new
misses replace the other. A successful check of the second slot promotes
it. Thus a burst of distinct states can leave the usual answer intact.
Consecutive equal orders without edits reuse the previous reply directly.

A saved version is valid when all recorded name and value pairs occur in
the current state. The check compares dictionary views without copying the
state. For a fixed key, the first read has the same result, so determinism
forces the same next read. Induction covers conditional branches, repeated
reads and the final score. Unobserved edits cannot change the answer.
Even a change of branch that preserves the score installs a fresh record
of reads on recomputation.

Ranking visits positions in ascending order. The first maximum, stable
heap selection and stable descending sort all favor earlier ties. When a
single key fills a batch, all positions tie regardless of the fields.

## Costs and limits

Under ordinary hashing, indexing and gathering take linear work in input
positions. Applying writes costs linear work in the supplied replacements.
Checking a version costs at most a scan of its distinct observed fields.
A miss can require the full batch and its field reads. Ranking n positions
takes O(n) for one winner, O(n log k) for small k or O(n log n) for sorting.
Large integers and hash collisions can add work.

Beyond replies, storage covers the field state, references to distinct
orders, one shared key index or the recurring orders' key indexes, up to
two read sets per recurring order and temporary space for a batch. There
is no field history per item. Disjoint inputs can pay for a discarded
index. One changed field can invalidate a long order, and alternating
among many field states can exhaust both slots. Cheap callbacks and short
jobs may leave little work to recover.

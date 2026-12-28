# Reuse a batch until an observed field changes

The first frame's edits establish the initial field values. One scan of the
remaining edit tuples identifies fields that ever differ from that state and
the last assignment to each. This needs the supplied finite job up front.
It checks no callbacks and reads no later item lists to predict field usage.

For a single frame, or a constant state and equal item tuples throughout, the
calculation runs once. If at most three quarters of the first 32 items (or the
whole shorter prefix) are distinct, it groups equal items before computing.
Otherwise it calls the two stages directly at each position. The prefix rule
is a heuristic. A distinct prefix can hide a long tail of duplicates.

## Tracking actual reads

The general path stores one final value per cached item and one post result
per distinct raw score, all local to this job. The field dictionary contains
every fixed field. The first lookup of a changing field during a score calls
the dictionary's missing-key handler. It records the item in that field's
set of readers and fills the key for the rest of the call. Repeated reads
then use ordinary dictionary lookup. After the call the temporary keys are
removed. Only a fresh bound lookup method is passed to each call.

For example, suppose a score reads a selector and then reads the selected
rate several times. A change to the other rate alone can leave that item
cached. Changing the selector requires evaluating the item again even when
both rates are equal. This records the newly selected rate before deciding
whether the reply can be reused.

Actual value changes drain the corresponding reader sets. Their union
identifies cached items to invalidate. Absent items are dropped from the
cache on invalidation and evaluated only if requested again. An older
branch's registrations may persist until its fields change. They can cause
extra evaluations. They cannot hide a dependency because every changing
field on the latest path is registered. If no observed value changes,
purity implies the same reads in the same order and the same score. After
the last assignment, the field becomes fixed even if that assignment
repeats its previous value.

## Reply reuse and costs

Equal item tuples preserve every position. With no affected items, the
previous immutable reply is ready to return. After repairs, all-results
mode can also reuse it when all final values are equal to their previous
values. For ranking, changed values strictly below the previous kth score
both before and after repair cannot enter the winners. Any other change
rebuilds the ranking. Equality at the boundary requires care because an
earlier tied position can win. A first maximum, stable heap selection or
stable descending sort keeps ties in ascending position order.

Setup takes work proportional to initial fields and edit records. Comparing
equal batches can still inspect all n positions. Repair work depends on
the sizes of drained sets, callback costs and observed reads. A new layout
or full reply rebuild takes linear expected dictionary work plus any
ranking, which costs O(n) for one winner, O(n log k) for a small heap or
O(n log n) for sorting. These estimates assume normal hashing and bounded
cost per integer operation. Large integers can cost more.

Storage beyond replies includes the current layout, fields, cached items,
distinct raw scores and retained field-item associations. Dense edits
affecting every item can force full recomputation with tracking overhead.
Short jobs with cheap callbacks and little reuse can favor a direct loop.

The differential checks recompute every position and sort by an explicit
score and index pair. They exercise conditional reads, simultaneous edits,
retired fields, duplicates, changed order, empty batches, large integers,
cutoff ties and seeded jobs in both callback forms.

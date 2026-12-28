# Pay for grouping when a batch shows repetition

The first job starts with empty histories. A short batch goes straight through both functions. A larger one can save work at two points. Equal items can share their final value under the current fields. Different items can also give the same score, allowing one call to post. For example, unique order numbers might resolve to just a few delivery zones.

## Deciding what to share

For 48 to 4096 entries, each stage samples up to 32 actual inputs, combining a short prefix with spaced positions. The score results used in the second sample are already needed for the answer. There are no extra callback calls for prediction.

A repeated sample value suggests grouping, with more repeats required on smaller batches. The threshold is the number of repeats times batch length reaching 512, roughly the number of pairs in a full sample. This is a heuristic. The next check counts actual distinct misses. If they exceed three quarters of the batch, the stage drops the table and evaluates directly, avoiding table writes and reconstruction.

A direct pass saves the input and output sequences. If the first and middle keys of a later, similarly sized request both occur in the old sequence, the candidate can build a table from the earlier results. Existing tables try ordinary lookups first. Each table holds at most 4096 entries and discards unused entries when new admissions would exceed that limit. Outside the size window, exact repeats and constant batches still have shortcuts.

## Why the answers agree

Sampling only affects the choice of algorithm. Reuse requires exact integer keys. Each table maps either items to final values or scores to final values. Expanding through the original sequence restores duplicates and order. A field update retires all item results before scoring, except for an unchanged single replacement. This covers conditional and repeated reads without storing dependencies. The post table remains valid because post depends only on its argument.

For k equal to one, the first position with the maximum value wins. For small k, enough copies of the maximum settle the whole reply. Searches resume after each match. Otherwise a stable heap selection or stable descending sort on ascending positions resolves ties. Identical final sequences can reuse the preceding ranking.

## Costs and limits

With ordinary integer hashing, evaluation takes expected linear work in the batch and any tables visited, plus callback and field costs. Ranking takes at most O(n log n) work for n positions. Storage beyond input and replies includes the fields, linear batch scratch and two bounded tables. Integer width and hash collisions can increase costs.

Sparse samples can miss repeated patterns or overstate them. A failed lookup can waste a partial pass. Materializing scores, testing for repeats and scanning for tied maxima can lose to cheap direct callbacks. Even a change to an unread field can force source recalculation. No state survives the job.

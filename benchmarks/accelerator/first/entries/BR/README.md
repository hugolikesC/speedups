# Reuse the last reply across a run of equal frames

A display may refresh the same ordered list many times between edits. Compare the entire tuple of items by value. If it matches the previous order and no field changed, append the previous immutable answer. This skips both callbacks and any ranking. An assignment replaces a value, so repeating the most recent nonempty assignment after any number of empty updates also leaves the state alone. For other writes in the same order, compare each replacement with the current field. A different order always gets a new positional answer. Even an empty batch applies its writes.

## What the first job pays for

A single frame goes straight to evaluation after applying its writes. For a fresh batch with at least 16 positions, count distinct items in the first 16. If at most eight are distinct, evaluate each distinct item in the batch once and gather the results in the original order. Otherwise evaluate every position. The sample affects cost only. Pure callbacks give equal results on duplicate items in the same state.

In plain mode, a changed order whose first item appeared in the previous batch can seed a dictionary from the previous complete values. It fills on misses and is dropped if both endpoints of a new nonempty batch miss. Repeated identical batches need no dictionary.

In watched mode, start with a copy of the fields. Defer tracking until a repeated order of at least two positions sees an effective change and a later, potentially different edit in that same order. The lookahead checks only tuples, skips empty and repeated writes and stops at the first different edit or order. Each skipped frame will also reuse its answer in the main loop, so these scans do not repeatedly traverse the same suffix. Build the index while computing the current reply.

## Why partial updates are safe

Record which distinct items read each field. On a change, remove the affected field lists and reevaluate their union against the fully updated state. If all distinct items are affected, discard tracking and evaluate directly for the remainder of this order. A changed order resets tracking.

An unaffected item would make the same first read and get the same value. By induction every later branch and read would agree too. Recomputing an affected item records its new reads even if the final value stays equal. Old memberships on unchanged fields can cause extra work after a branch switch. They cannot hide a required update.

For all values, any change after postprocessing requires gathering again. For ranked replies, changes strictly below the previous last winning value on both sides cannot affect a winner. Keep those changes in the cache for later promotions or demotions. Reconsider ties at the cutoff. The first maximum wins for one position. A stable descending sort of positions preserves ascending indices on all other ties.

## Costs and limits

For n positions and w writes, a replay can still compare O(n + w) elements. For example, 48 equal frames with 100 distinct items and no writes need 100 calls to each stage across the job, versus 4,800 in a direct position loop. This count excludes equality tests and output operations. A fresh result takes a linear pass plus callback work and O(n log n) worst-case sorting for multiple winners.

Tracking pays for each read and each visited membership, assuming ordinary hash costs. It stores the order, distinct values, fields and up to one membership per item and field pair. The plain dictionary can grow to the number of distinct items in the job. All state expires on return. Cheap callbacks, long equal prefixes with different tails, misleading samples, colliding integer hashes or a shared field that invalidates everything can erase the benefit. The first dense update still pays to discover the fan-out.

Run `python3 -B -bb check.py` for differential checks against full recomputation and explicit position tie breaking.

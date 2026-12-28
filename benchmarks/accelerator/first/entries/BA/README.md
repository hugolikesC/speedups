# Share postprocessing across a short job

Different inputs can produce the same intermediate integer. Even after an edit changes which fields a score reads, the final function still depends only on that integer. This implementation groups the actual scores from one job and calls post once per distinct value needed. It needs no prior calls or guessed range.

A ranking can sometimes avoid post entirely. If every raw score in a frame is equal, all positions must tie, so the first k positions win. With scores modulo three, the rows (3, 6, 9), (1, 4, 7) and (1, 2, 2) need post only for 1 and 2 when ranking. A full map needs 0 as well. For a general pure post, any unexamined score in a mixed row could produce the largest or smallest result and change the first winner.

## Setup and reuse

One frame takes a short path. Equal inputs allow a broadcast or an immediate tie. A frame of two positions with different scores needs only two post calls and a comparison for ranking. Larger batches use an ordered dictionary to detect repeated scores. If all are distinct, the code maps post directly. Otherwise it replaces the values in the existing dictionary while preserving its keys and order.

When only the first frame can have edits, one field state covers the job. Scores can then be shared by source key. For a full reply the implementation composes both stages before expanding repeated keys. With later edits, the implementation applies each change before scoring that frame, even if the frame is empty. It saves raw rows for a final pass, so the only values shared across different field states are results of post. This requires complete jobs and pure callbacks.

Expansion preserves every input position. A single winner uses the first maximum. Larger rankings use a stable descending sort of positions, keeping earlier ties first.

## Costs and limits

For N positions, F frames and E initial and replacement fields, expected work outside callbacks and sorting is linear in N + F + E under ordinary dictionary and integer costs. Sorting a row of length n costs at most O(n log n). Temporary storage can reach O(N + F + E) references even for a small ranking. Large integers or colliding hashes can increase costs.

Cheap injective scores leave little to share. Building a dictionary, storing rows and expanding answers can cost more than a direct loop. Later edits trigger fresh scoring even for unused fields. Mixed rows with duplicate sources can repeat score calls in the single frame and changing field paths.

The check compares complete results with independent per-position evaluation and a full sort. A separate instrumented pass checks the exact set and number of post calls.

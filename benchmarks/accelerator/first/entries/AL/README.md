# Ranking a recurring batch through bursts of updates

A single frame pays for a field dictionary and a direct mapping. For 16 or more items, the mapper first counts distinct inputs in the first 48 positions or the whole frame if shorter. If at least a quarter of these positions repeat an earlier input, it caches the combined score and post result by item. This decision uses no callback evaluations. A misleading prefix can waste a cache or miss reuse.

## Selecting positions

One winner takes a maximum and its first position. Small frames and requests for more than one eighth of the positions use a full stable descending sort. The remaining cases use a cutoff.

For n positions and k winners, take every floor(sqrt(n/k))th value starting at zero. This gives at least k real positions. The kth largest sampled value is a lower bound on the full kth largest value. If the last computed ranking had the same length of input, look up its k positions in the **current** scores. Their minimum gives another lower bound. Take the larger bound. This remains valid even if the witnesses overlap or every old winner has fallen in rank.

Collect the positions strictly above that cutoff in input order and sort them stably by descending score. If fewer than k qualify, at least enough tied positions exist to fill the gap. Find them in ascending order, resuming each search after the previous match. For example, with a cutoff of 5 and scores of 5, 2, 8, 5, 5, the first three positions returned are 2, 0, 3. A constant sample permits a shortcut only after verifying that the whole frame is constant.

For m sampled positions and h scores above the cutoff, selection costs O(n + m log m + h log h) for unit cost comparisons. Ties at the cutoff need at most one additional linear scan. Regularly spaced low values can put nearly everything above the cutoff and add work to a full sort. A tight cutoff can leave only a small upper tail to sort.

## Reusing a job's work

With several frames, one cache stores post results by raw score and another stores final values by item. Watched scoring records the union of fields read to produce the item cache. Changing any of those values clears the whole item cache and invalidates its last input match. Other edits cannot change a previous read or the first branch leading to a new read, given pure deterministic callbacks. The raw score alone determines the post result. Empty frames still apply edits.

When a valid last input repeats, keep a separate snapshot of that batch, its values, its answer and the recorded fields. Count how many saved fields differ from their saved values, updating the count on each edit. Matching items and zero differences permit replay, even after a burst of distinct frames that temporarily changed a watched field. Another observed repeat can replace this snapshot. Equal final value tuples also permit reusing a ranking regardless of how those values were computed.

All reuse ends with the job. Tuple comparisons can scan a whole frame. Promotion copies the recorded fields, which may include fields used by unrelated items. An edit to one such field can prevent reuse for the entire batch. With cheap callbacks, mostly unique items or frequent invalidation, direct evaluation may cost less. Beyond the replies, storage scales with the fields, distinct items since invalidation, distinct raw scores across the job and the largest frame. Dictionary costs assume ordinary hash distributions. Large integers can increase hashing and comparison costs.

Run `python3 -B -bb check.py` for direct differential checks with a full positional sort, including edits during empty frames, restored branches, sparse winners, ties and uneven sample coverage.

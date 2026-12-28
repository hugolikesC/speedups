# Expire a result on the next change to a field it read

A job supplies all its edits up front. The calculation can use that information to schedule one expiration per cached input key, even when a score reads many fields repeatedly. No earlier run or sample calculation is needed.

## Sparse edits

The first frame's replacements establish the starting values. A pass over the later edits records each value and the first frame that replaces it with a different integer. A value that survives the job ends just past the last frame. Scores still see only the values in force for their own frame.

The reader keeps the earliest end frame encountered during one score call. Each read needs a field lookup and a comparison. Repeated reads add no records. The key goes into one expiration list, or none if its answer remains valid through the job. Before processing a frame, the engine drops every key on that frame's list from the result cache, even if the request omits it.

This works for conditional reads. Until the first change to an observed field, a deterministic calculation receives the same reply to every read, so it follows the same branches. For example, a selector might switch from a left setting to a right setting with the same value. The selector change expires the key. Its next evaluation records the right setting's expiration even if the output is identical. A later edit to the left setting no longer affects it.

## Paying for setup

The schedule is built only when the mean number of listed replacements after the opening frame is positive and at most half the field count. This is a cost heuristic. With denser edits a real change clears all input results, and callbacks read the current dictionary directly. Static jobs need no expiration lists. A cold batch with distinct keys can skip caching when the job ends or an untracked update immediately follows.

For reused work, one set identifies distinct requested keys. The result dictionary stores their final integers, and a separate dictionary shares postprocessing across equal raw scores. A gather restores position order including duplicates. A repeated order can reuse its set and gather, or its complete answer if all requested entries survived.

Ranked replies reuse a prior ranking on equal ordered values. The first maximum wins a single place. For a short list of winners, enough copies of the maximum allow forward searches through disjoint slices of the order. Otherwise a stable descending sort keeps earlier positions first on ties.

## Costs and limits

For ordinary hash costs, building the schedule takes linear work in fields, frames and listed edits. Each scheduled evaluation adds at most one later deletion. Set operations and gathering take expected linear work in requested positions and expirations. Sorting a frame of n positions can add O(n log n) work. The live tables hold distinct input keys and raw scores, plus the schedule, pending expirations and temporary storage proportional to a frame. Returned replies also take space. Large integers and hash collisions can increase costs.

The method needs the job's edit stream in advance. Frequent changes to one widely read selector can invalidate almost everything even with few edits. Conversely, a broad refresh can discard many unaffected keys. Cheap scores on mostly distinct requests may not repay the table setup. A long stream of new raw scores can grow the postprocessing table throughout the job.

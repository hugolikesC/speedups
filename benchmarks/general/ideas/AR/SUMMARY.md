# Reusing runs of unchanged pages across consecutive jobs

Suppose a calendar view merges overlapping appointments separately for each day. A user edits Tuesday. If the other days still occupy the same positions and the rule for merging nearby appointments stays fixed, the view can keep their merged intervals. How much work should the view spend finding reusable days if the user might open a different calendar?

## What counts as an unchanged page

The cache in `experiment.py` keeps the last job's input tuple, output tuple and plan. A page is one independent unit of work, such as a day of appointments, a paragraph to wrap or an image tile to summarize. The plan holds shared settings such as line width. Each result must depend only on the plan, page and position. Include the total page count in the plan if it affects a result.

Jobs run sequentially. The calculation must be pure and total. Pages, plans, results and all nested data must be immutable. Callers must accept shared results. Editing a page means replacing it. Keeping the old object alive makes an identity check an exact version test. A fresh copy with identical contents may trigger a harmless rebuild. An edit in place could silently return stale data.

The first job builds all results. A new plan also requires a full build. If the plan and input tuple are the same objects as before, the full answer is available immediately.

## Finding runs

For a new tuple under the same plan, compare pages at corresponding positions up to the shorter length. For positive stride B, rotate the first probe among the first B available positions. After a mismatch, advance by the stride. After a match, check adjacent pages in both directions until a mismatch or boundary. Searching backward recovers the start of a run that began inside a skipped gap. Resume one stride beyond the mismatch on the right.

Only verified matches supply old results. Compute every other page once and assemble the answer in order. No position is probed twice. Every unchecked gap is shorter than the stride, so every unchanged run at least that long is found in full. With a stride of 16 and 96 comparable pages, a search with no hits makes at most six probes.

## What the checks showed

The demonstration compared complete answers with direct computation for paragraph wrapping, tile histograms and calendar merging. One trace ran 32 jobs of 96 pages per program, mixing identical inputs, new tuples of old pages, wholesale replacements, local edits and a plan change. Counts include the first build.

Direct computation made 3,072 page calls per program. Exhaustive checking and stride 16 each made 1,088. They used 2,112 and 1,280 page identity tests respectively. Both visited 69,632 tile samples compared with 196,608 for direct computation.

Both policies tested the plan 31 times and the input tuple 30 times. Each replaced the saved references 24 times and wrote 1,728 result references into new tuples. A mixed answer still needs one slot per page. Holding one previous job retains everything reachable from it, and old and new data may coexist until the call finishes.

An adverse sequence changed only the six probed pages on each transition. Over 17 jobs, stride 16 rebuilt all 1,632 pages, as did direct computation. Exhaustive checking needed 192. Scattered expensive matches favor checking every position. Cheap calculations on unrelated pages may justify skipping discovery entirely.

## Applying the idea to exports

The programs in `trial.py` compute discounted line totals in growing orders, feature bounds in scrolling map windows and search terms in a rolling document feed. The adverse case shuffles search results. Here rows are independent of position. The method checks whether a complete suffix of the previous export matches the next prefix byte for byte at record boundaries. It can then reuse the ordered results for those rows and split only the new tail. A failed check falls back to a cache keyed by exact row contents.

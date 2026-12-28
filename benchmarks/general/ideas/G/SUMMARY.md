# A two-interval cache for overlapping range requests

An audio editor scrolls from frames 0 through 63 to frames 16 through 79. For each frame, it computes the minimum, maximum and sum of squares of 32 samples. Comparing endpoints identifies 48 waveform points it can reuse, even if all samples differ.

## Using replies as the index

Start with an empty cache. Apply a function to each position in order. Keep the returned tuple with its endpoints if it fits. Reuse can begin on the second request without a preliminary scan or a table of keys.

Keep up to two intervals under a shared limit on result slots. An exact match returns a saved tuple. A contained range needs a slice. For partial matches, walk the intervals from left to right, taking their overlap from the one that starts later. Build one tuple from the saved runs and up to three gaps. Evaluate only the missing positions. Direct indexing avoids walking a long prefix to reach a short tail.

In the audio example, two full replies need 128 slots. With a budget of 96, keep the second reply and copy the first 16 references from the earlier one. This covers all 80 frames. If only the union fits, keep the longer reply intact and slice the shorter one's unique end. An oversized request can use saved results without displacing them.

Normally keep the new reply plus one old interval that adds coverage and fits. A hit gives one interval a second chance on the next disjoint request within budget. If both fit, the old interval keeps priority. Otherwise, skip that insertion once.

Suppose the first two requests from an empty cache together touch no more distinct positions than the budget allows. Disjoint ranges fit as they are. If they overlap, trimming or keeping the enclosing range preserves their union. Even an oversized third request can reuse that union. This guarantees exactly one function call per distinct position across all three requests.

## What the counts show

In `experiment.py`, each cache starts empty with 96 slots. Every ordered reply is checked against direct evaluation. Four alternating audio views requested 256 points. Direct evaluation and a cache of exact replies each made 256 calls. The interval cache and a least recently used cache of individual positions each made 80. The interval cache examined four interval records and made one retention check. The individual cache made 256 lookups. These operations have different costs.

On five duty roster requests for 175 day entries, direct evaluation made 175 calls, the individual cache made 168 and the interval cache made 127.

In a separate run, the caller switched to a new 60-day range and repeated it. Protecting the old range meant computing the new one twice. Across four requests for 194 entries, the interval cache made 180 calls and the individual cache made 120.

## Where reuse applies

Positions must be stable integers. Each reply must fit in memory. Calls must always succeed, have no side effects and return the same immutable value for a given position. Callers must accept shared objects. Use serial calls without reentry. Clear the cache when the data or settings change. Building a random-access index for a stream is extra work.

The budget counts duplicate slots in overlapping replies. It excludes value sizes, temporary outputs and evicted tuples still held by callers. Assembling a reply can still copy every reference. Eviction can release a whole tuple. Disjoint scans save no calls. Three disjoint ranges can evict one another even when all their values fit.

For a known batch, `trial.py` sorts and merges overlapping requests, processes each merged range and slices the results into request order. Three programs expand tabs near source diagnostics, decode accelerometer packets around alarms and count inked pixels per scanline in overlapping print crops. The adverse case expands repeated form lines in disjoint sections. Equal text at different positions offers reuse by value that interval overlap cannot detect.

# Repairing top k after a splice or rotation

`kernel.make(score, post, initial, k, capacity)` builds one online stream. Call `apply(items, changes)` on that stream for each tuple of integer keys. A plain stream uses `initial=None`. Otherwise the stream privately copies the dictionary and applies absolute replacements before scoring. Callbacks must be pure and deterministic. A full reply with `k=None` contains every final score. A positive k asks for the best k positions in descending score order with earlier positions winning ties.

## A bound that moves with the data

Rank position i by the pair (final score, −i), largest first. For a small k on a frame that fits, save up to max(16, 2k) leading pairs and an upper bound (t, −b) on all omitted pairs. The saved list contains **every** pair strictly above that bound. The first omitted pair gives such a bound after a stable sort. For a single maximum at i, use its score and b = i + 1.

An omitted tie can only occur at or after b. Replace old positions [l, r) with new positions [l, s). If b precedes l, leave b unchanged. Otherwise the earliest possible surviving hidden tie moves to max(b, r) + s − r. For a left rotation by c, use max(0, b − c), keeping b equal to the length if no hidden tie was possible.

Translate saved positions, discard deletions and score the new middle. Filter against the translated bound and sort the survivors by pair. Every omitted position still lies at or below the bound. With at least k survivors, the reply is exact and the kernel skips building a dense vector of scores. Trimming excess leaders raises the bound to the first discarded pair. If too few survive, scan the vector from b for ties at t, then select afresh if lower scores are needed.

One checked example rotates 199 consecutive keys left by 41 with scores modulo eight and k equal to 11. The original 22 saved positions have score seven. The bound moves from index 176 to 135. Sixteen pairs still qualify, enough to answer without a new score vector. The rotation itself still needs verification.

## Discovery and costs

* Exact tuple comparisons check shared ends or both pieces of a proposed rotation. A short repetition must pass a full shifted equality test. Ranking a repeated motif visits equal-score offsets in position order, including the partial final copy. Failed proposals fall back to ordinary mapping. Full replies can copy verified score slices.
* Watched misses record the distinct fields read by each key and a reverse index. A changed field evicts all its readers. Any first divergent read would have appeared on the saved path, so surviving results remain valid even with branching. For a few invalidated keys in an unchanged frame, a bounded search must account for every occurrence before reusing either outside slice.
* For n items, discovery can take O(n) comparisons and temporary space. With d new middle positions and g saved leaders, successful repair on matched inputs makes d source lookups for scoring and costs at most O((d + g) log(d + g + 1)) for ranking. A match found only after mapping can still save ranking work. Cold selection or a failed repair can require O(n log n). These bounds exclude callbacks, integer size and cache maintenance. Cheap callbacks, scattered edits, large k and frequent loss of the cutoff can favor direct evaluation.
* Source entries store final values. A separate LRU caches post inputs. Capacity C bounds each cache and the length of the single retained frame. At zero only field state persists. Overflow may require rebuilding indexes and can retain just the keys in the first C positions. For F fields and E live key-field relationships the logical state takes O(F + C + E) space, with E at most CF. Invalidation visits affected reverse lists and removes all edges of evicted keys. Temporary entries and their edges can span the whole frame.

The transferable part is the bound on omitted **positions**. A runtime receiving verified edit ranges directly could use the same repair without discovering shared runs by comparing full tuples.

Run `python3 -B check.py` with Python 3.10 or later. It compares replies against direct evaluation and checks each retained bound, the consistency of reverse links, cache limits and saved replies.

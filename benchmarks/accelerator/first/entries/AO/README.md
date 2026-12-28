# Keep a repeated batch available through a burst

The first frame both computes its answer and supplies the first batch worth protecting. A single-frame job ends there. On longer jobs, a second slot holds a recent request. A run of unrelated requests can replace that slot without evicting the protected batch. The second batch earns protection after two consecutive replays. When both answers are still valid, the displaced batch stays available for alternation.

For example, after requests A, A, B, C, D, A with unchanged fields, the last A can reuse the first answer, including its position ranking. A different order requires a different answer. When the first key of a new batch also occurs in the protected one, the implementation may build a key-to-result dictionary from the work already done. It tries that index when both end keys are present. A miss triggers evaluation of the distinct missing keys and a fresh gather in request order. An index that grows past twice the protected batch length is discarded.

## Field changes

The second slot always agrees with the current field state. Any effective change prevents direct reuse of that slot for the frame. The protected batch and its index have a separate validity check. On the first change to each field, a dictionary remembers its value at protection time. Returning that field to its original value removes its entry. An empty dictionary proves that every field agrees again, even after many intervening edits. Promotion resets both the dictionary and the index.

This check covers conditional and repeated reads without recording dependencies. Even an unused field change can prevent reuse. A change to the fields cannot invalidate a list of distinct input keys, so that part of a repeated request can still be used.

## Fresh calculations

Small batches go through the two map stages directly. For larger batches a strided sample can rule out building a candidate table as a cost decision. When the table is built, grouping requires at least a quarter of the positions to be duplicates. With at least 128 score calls, the implementation also checks for repeated intermediate values before applying the final transformation. No callback runs on a probe value. Purity permits equal inputs to share a result. Expansion restores every occurrence before a stable descending position sort, so equal scores keep their original order. A single winner uses the first occurrence of the maximum.

## Costs and limits

With ordinary hash costs, change tracking takes linear work in the submitted edits. Equality comparisons and gathering can each inspect a whole batch. Index construction is limited to protected batches at most three times the current length. Fresh mapping and grouping need linear work plus callbacks. Ranking takes up to O(n log n) comparisons for n positions. Apart from replies and inputs, live storage is linear in the largest batch and the number of fields.

Sampling can miss periodic duplicates. Endpoint probes can miss an almost complete overlap or trigger work on two nearly disjoint batches. Cheap callbacks, large distinct intermediate values, frequent field changes and a long sequence of unique batches can favor a simple loop. The thresholds are heuristics. Only full equality, exact field restoration and successful key lookups authorize reuse.

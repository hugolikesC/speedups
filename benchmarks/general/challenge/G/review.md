# Reuse by position and by value

A batch of overlapping excerpts can benefit from two independent properties. Requests may share source positions, and distinct positions may hold equal records. The first property supports conversion of each covered position once. The second can reduce calls further for pure functions on hashable records whose equal values are interchangeable.

Run `python3 -B check.py PATH_TO_TRIAL_PY` beside `competitor.py`. The table reports converter calls. The paired numbers are for seeds 1 and 2.

| Job | Direct | Strong | Submitted overlap method | Competitor |
| --- | ---: | ---: | ---: | ---: |
| Excerpts | 3120 / 3120 | 389 / 390 | 389 / 390 | 389 / 390 |
| Alarm clips | 8359 / 8559 | 2886 / 2864 | 779 / 792 | 779 / 792 |
| Print crops | 14785 / 14784 | 7634 / 7597 | 847 / 846 | 847 / 846 |
| Report sections | 800 / 800 | 12 / 12 | 800 / 800 | 12 / 12 |

Ordered disjoint requests bypass indexing. Otherwise the competitor maintains a sorted list of disjoint spans, merging exactly those a new slice intersects. Reaching more than 32 spans back triggers a sorted retry to bound list shifts. After sorting only the last span can overlap a new request. Planning takes `O(q log q)` work for `q` requests and linear work if the index never exceeds 32 spans. Each nonempty request fits in the span with the greatest start at or before its own. Looking up that span and slicing its converted tuple restores request order.

The code samples up to 32 covered positions from the edges of the span sequence. At least eight samples with at most 75% distinct records trigger a batch-local dictionary. Multiple-key `itemgetter` builds tuples directly from it. Otherwise a native map handles each span. In an extra example with eight repeated labels and three intersecting windows, the competitor samples 32 positions, performs 160 dictionary reads and converts eight records for 288 output slots.

**Limits.** A fresh value-only cache also attains every minimum in the table, with a lookup per output slot. The competitor pays for sampling, indexing and copying references. It can retain all converted spans and a dictionary until the batch finishes. Cheap converters can leave little work to save. When all repetition lies between unique edges, the test records 128 competitor calls against 33 for the strong control. Neither elapsed time nor a universal speed advantage follows from these counts.

# Suppress duplicates before and after scoring

Each job starts without a table. A single request with fewer than eight items runs both callbacks directly. For larger batches, the first opportunity to save calls is a repeated input. The second is a repeated raw score. Even a batch of distinct inputs can share most of its postprocessing.

At either stage, sequences shorter than eight pass through. For at least 96 entries the code samples 64 values from the start, middle and end. If all differ, it skips grouping. Otherwise it builds a dictionary in first occurrence order, keeping the compact layout only if it removes at least one eighth of the entries. The two thresholds control overhead. Neither affects the answer.

The second stage sees only the scores of the first stage's retained keys. Expanding its answers by raw value gives one grade per retained key. Expanding by key then restores every original position. These joins are exact because both functions are deterministic for fixed fields.

## Reuse during one job

A changed field discards all earlier source results before the next calculation, including when a branch changes which fields are read. The same items can still use their previous layout. Postprocessing depends only on the raw integer. It stays valid across field changes.

Identical input columns can reuse their complete results. For a different column with at least eight entries, a familiar first key triggers a lookup table. Exact membership determines every hit. Missing keys are evaluated once each. Tables larger than three times the current column length are dropped after use. An unchanged grade vector on the same ordered items also preserves the ranking.

## Position ties

For example, inputs of 4, 7, 4, 7, 2, 4, 7, 2 with identity callbacks need only three distinct scores. The best two positions are 1 and 3. When a unique winning key covers the request, successive searches for that key advance past each hit and avoid expanding the grades. For first place alone, the earliest retained key with the best grade wins even across ties. For multiple places shared by several keys, the expanded grades give the exact interleaving. The fallback sorts positions stably by descending grade.

## Costs and limits

With ordinary dictionary costs, processing is linear in total positions and field updates plus initialization, callback work and any fallback sorts. Sorting a frame of n positions costs O(n log n). Temporary storage is linear in the largest frame and the field count, in addition to returned tuples. Large integers and hash collisions can raise lookup costs.

Samples can miss repetitions outside their windows. Disjoint frames sharing just their first item can waste a table build. Frequent edits to unrelated fields force fresh scoring, and sparse ties may pay for a maximum scan followed by a sort. Cheap callbacks can cost less than grouping and restoring the data.

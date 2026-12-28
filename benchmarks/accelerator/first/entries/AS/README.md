# Short pipelines with selective sharing

Each job starts from its own settings. For a small single plain batch requesting all outputs, two lazy maps feed one tuple constructor. The ordinary plain path also uses this composition, with no intermediate array of raw scores. A watched batch instead evaluates both functions in one list comprehension. Each score receives a field lookup for that call only. The implementation trusts the input contract.

## When work can be skipped

* With no replacements, an equal consecutive item tuple gives exactly the previous answer, including every tie. Any field replacement clears the lookup table and blocks this replay, even if the replacement repeats an old value.
* Outside the single small plain shortcut, a uniform batch needs one final value for all outputs. For ranking, all its positions tie, so the first k positions win without a callback.
* For 64 through 4096 positions, the first 16 items give a cheap indication of repetition. At most ten distinct keys trigger grouping. A dictionary collects the whole batch in first occurrence order. Only missing keys go through the two callbacks. A second pass looks up every requested position, preserving duplicates and order. The table can survive further batches under the same settings. It is cleared before filling if the old size plus the current distinct count would exceed 4096.

The sample makes no claim about unseen keys. Every reused value has an equal integer input and unchanged settings. Purity makes this sufficient even for scores with conditional reads. All decisions are local to this call.

## Position order

A single winner is the first position of the maximum. In a grouped batch where k is at most an eighth of the length, the maximum may fill the entire result. If its count suffices, successive searches start just after the preceding match, scanning disjoint ranges. This includes ties between different keys. Otherwise a stable descending sort of positions by final value preserves earlier positions within ties.

## Costs and limits

Ordinary evaluation and lookup take linear expected work per batch, apart from callbacks and the cost of hashing or comparing large integers. The general ranking path sorts in O(n log n) time. Peak temporary storage is linear in the batch length plus the settings and bounded table, in addition to retained answers. Nothing is kept between jobs.

A repetitive prefix can lead into a unique tail, paying for a dictionary with little sharing. A diverse prefix can hide later repeats. Integer hash collisions can also make a table expensive. A rare maximum adds scans before sorting. Frequent writes to unrelated fields discard useful work, and distinct items that converge to one raw score still repeat the second callback. The thresholds limit setup and are heuristics.

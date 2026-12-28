# Replay a frame before building a dependency index

The first frame needs only its own input. A one-frame job uses the field dictionary directly. In a longer watched job a second dictionary fills on the first read of each field. It records which values could matter without recording a list of readers for every item. Plain jobs need neither dictionary.

On the next frame the loop commits all edits, including those on an empty batch. An edit matters for replay only if it changes a recorded value. If no such value changes and the integer tuple compares equal, the previous reply is exact. For example, a calculation that chose the east display after reading a selector can ignore an edit to the unused west display. Editing the selector itself requires reconsideration, even if both displays currently give the same answer.

## Paying for finer reuse

A constant batch can share one evaluation. On longer batches a short prefix and a count of the first key suggest when to check the full number of distinct keys. If at least half the positions are repeats, a table maps keys to final values. Overlap between successive batches can also justify indexing the previous results. An ordered gather looks up every position and computes missing entries. Only exact keys authorize hits. Integers outside the open interval between the negative and positive integer hash modulus bypass table admission to avoid long runs of equal hashes.

A relevant edit normally discards the table. When few recorded fields change, requests overlap and another frame remains, the loop can instead start an empty table with reverse links. It records every field each admitted key reads. A change removes subscribers before reuse. A key that switches branches can retain old links to unchanged fields, causing harmless extra eviction. A newly read field always gets a link. With unchanged observations, determinism forces the same next read and eventual result by induction. This also explains why retaining extra field names is safe.

If one update removes most entries or new entries in a warm gather exceed half the batch, further promotion from earlier frames stops for this job. Full-frame replay and duplicate detection remain available. A misleading sample can waste setup or miss reuse, including after a brief burst of unrelated work.

## Costs and limits

Tuple comparisons, duplicate probes and gathers can each take linear work. Under ordinary dictionary costs the evaluation path is linear in total positions, edits and observed reads plus callback work. Removing a subscription can be charged to an earlier read. Space beyond the replies covers the field dictionaries, recent frame values, the current key table and its subscriptions. Old branch links can accumulate up to the number of distinct key and field pairs read while that table lives. Very large integers add their own comparison and arithmetic costs.

Ranking reuses the last order if all final values agree. Otherwise a first maximum, stable heap selection or stable descending sort over increasing positions preserves ties and duplicates. Fresh selection costs up to O(n log n) for n positions. Cheap callbacks, constantly changing keys or one shared field that invalidates most entries can favor direct evaluation.

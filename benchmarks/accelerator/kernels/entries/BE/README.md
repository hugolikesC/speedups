# Bulk gathers with deferred cache admission

`make(score, post, initial, k, capacity)` creates one online stream. Call `apply(items, changes)` for each frame. The input order and duplicate positions are significant.

## Gathering and updates

The stream is a dictionary from source key to final integer. For two or more positions, `operator.itemgetter` gathers the answer in tuple order using the interpreter's dictionary lookup loop. Only misses enter Python's `__missing__`. A second dictionary shares postprocessing across distinct keys with equal raw scores. Even temporary results stay available throughout a frame. With capacity zero both tables clear before return.

A watched stream copies its fields. During an admitted calculation each read adds the current source key to a subscriber set for that field. A batch collects subscribers of all genuinely changed fields and removes those keys from every index before gathering. A surviving calculation sees the same answer to every prior read, so determinism gives the same branches and result. Recomputed keys subscribe along their new paths. Overflow keys use direct reads since their entries will expire immediately.

Up to two ordered replies can replay on exact tuple equality. Their combined input length fits the capacity, all keys are resident, and any removal of residents clears both replies. Integer tuples keep earlier answers independent of later frames.

## Scans at the capacity boundary

Resident hits never move entries. Fill free slots in insertion order and discard the overflow suffix **after** gathering. On the first overflow of the post table, keep its newest entries instead. This gives the end of a repeated scan a chance to reuse postprocessing while the source cache covers the beginning.

For example, with capacity 64 and a fixed cycle of 65 distinct keys, the first cycle fills 64 source slots. Each subsequent cycle needs one source calculation, even with singleton requests or alternating blocks. For identity callbacks the omitted key's post result survives too. The check counts distinct missing inputs before each gather over eight cycles, yielding 72 source misses and 65 post misses in each of these partitions.

To adapt when a scan changes, each table counts discarded entries. After a capacity's worth of discards it takes a set of residents. Subsequent observations subtract keys from that set. Source observations use bulk set difference, including ordered replays. The post table observes raw inputs only on source misses. After at least two nonempty observation frames and twice the capacity in references, unseen residents expire. An empty set ends the sample early. This removes per-hit recency updates and protects the 65-key cycle because all 64 residents recur within the window. A phase change can leave stale entries in place while pressure builds. Long gaps or skewed duplicates can also evict useful keys.

## Ranking and cost

A single winner uses the first maximum. Small frames or large selections use stable sorting. For sparse selections a previous threshold filters current positions. If at least k survive, every omitted value is strictly lower. Otherwise a stable heap selection on the entire frame recovers the winners. A threshold near rank 2k gives room for movement. Ties can still force a full sort.

With ordinary dictionary hashing, gathering takes linear work in frame length plus callbacks and reads. Copying or sampling a full cache can cost O(capacity). A broad invalidation may touch all field subscriptions. Ranking costs at most O(n log n) for n positions. With F fields, persistent storage is O(F + capacity + D) entries for D live subscriptions, at most F times capacity. Temporary storage adds O(n) entries. Integer sizes and hash collisions affect actual costs.

A runtime can adopt deferred trimming and pressure-triggered sampling independently of the callbacks. Cold, mostly unique frames pay for temporary dictionaries and miss dispatch despite little reuse. The checks establish exact replies and work counts, with no elapsed-time comparison.

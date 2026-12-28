# Grouped invalidation for ordered maps and top k

A single dictionary maps each cached source key directly to its final integer. A lookup miss runs the score and checks a second dictionary keyed by the raw score before running the post function. Different source keys can share the second computation. The two dictionaries have independent lifetimes.

## Tracking conditional reads

For watched inputs, a recording reader adds field names to a scratch set. Repeated reads cost one membership insertion attempt each. Keys that read the same set of names join one group, even if their read order, branches or results differ. Each field indexes the groups that use it. Consecutive misses with the same read set can append to the current group after a set equality check, avoiding a fresh immutable set and group lookup.

Every actual field change contributes its subscribed groups to a union. Once all replacements are in force, the kernel drops each affected group and its source entries once. A change to an unused field has no subscribers. An empty read set stays valid. If all groups are affected the kernel clears the source indexes together.

For a surviving key, the first read must still return the same value. Determinism then gives the same next read and reply, successively through the end of the score. A change to a routing field drops the old entry, so its next evaluation records the newly chosen path. Post results remain valid because they depend only on their integer arguments.

## Ordered replies and capacity

An unchanged retained request with no invalidation reuses its reply after checking item order. Otherwise a pass of dictionary lookups emits the values in order. Ranking reuses the previous positions if the entire value sequence is equal. A single winner uses the first maximum. Small selections keep a heap ordered by value and negative position. A later tie cannot displace the current cutoff. Larger selections use stable descending sort.

Within a frame even unretained keys can share work. With capacity C, at most the first C new source misses need recording. On overflow the kernel keeps the first C distinct requested keys or all requested keys if fewer. Each survivor was already valid or was among those recorded misses. Groups lose discarded members and empty groups are unlinked. The post dictionary keeps the newest C insertions. An ordered frame is saved only if all positions fit and C is positive. Zero capacity discards both dictionaries' contents after each frame.

## Costs and transfer

Under average hash costs, changes cost a pass over replacements, the affected field subscriptions, the signatures removed and their member keys. Rebuilding a frame of n positions takes n lookups plus misses and recording work linear in the number of reads. Overflow can add a pass over n + C entries and removed subscriptions. Ranking costs at most O(n log(k + 1)). Integer and field name costs depend on their lengths.

With F fields and D field-to-group links, persistent live entries use O(F + C + D) space. D is at most F times C. Hash tables can retain spare storage up to their high water marks. Temporary entries add O(n + C) plus up to C extra signatures and their links. One recording set uses at most F names.

For a runtime, keeping the dependency index separate from the final values removes dependency checks from each cache hit. This helps most when many keys share a few stable routing paths. Broad changes can force repeated recording, disjoint paths reduce sharing, and oversized frames can evict useful keys near the end of a batch.

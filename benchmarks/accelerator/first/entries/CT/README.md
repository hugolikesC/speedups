# Reuse at either stage of a first job

A batch can repeat requests, or distinct requests can produce the same raw score. The two opportunities need different keys. For example, many distinct routes might fall into a few duration bands. A change of route conditions can invalidate the route answers while the display rule for each band remains valid.

## Decisions within the job

* Batches below 32 or above 4096 positions take a direct path. For other batches the first 32 items suggest grouping when at most 20 are distinct. If at least half of the distinct sample also appeared in the previous sample, the program can start retaining answers even for a batch with many distinct keys. A complete dictionary lookup can also succeed immediately. A late miss discards the partial lookup without calling either callback.
* Grouping finds the actual missing keys. If more than seven eighths of positions need new scores, the program normally switches back to direct evaluation. A recurring sample can still start an empty table when another frame remains. No pilot scores are discarded.
* For at least 64 new scores, at most 16 distinct values in the first 32 suggest caching the final transformation. A nearly unique batch can bypass an empty output table. This table needs only the exact raw integer because the final function has no other inputs. Both tables expand results back into position order.

For a first batch cycling through eight keys 16 times, the item table requires eight score calls and eight final calls for 128 positions. For 128 consecutive integers scored modulo four, the direct scoring pass calls the score 128 times and the output table calls the final function four times. The samples only guide the work. They never certify a hit. A misleading prefix can waste a dictionary construction or hide profitable repetition. Simple arithmetic can cost less than managing the tables.

## Watched inputs

Actual field changes clear untracked item results. After a change and a recurring sample, an empty item table can begin recording which keys read each field, provided there are at most 128 fields. A changed field then removes those keys. If none of the fields read by a key changed, its first read, every subsequent branch and its final result remain the same. A changed branch condition therefore forces a fresh observation. Old associations may evict an extra answer after a branch switch, which is safe. Losing more than half the stored answers clears the table and suspends tracking for the current and next two frames.

Equal consecutive item tuples share a reply if no field changed. After a change this shortcut also requires the preceding reply to have come entirely from the tracked table and no stored key to have been removed. This distinction matters when a direct batch between two cached batches read different fields.

## Ranking and bounds

The first occurrence of the maximum wins a single-place query. For small positive limits relative to batch size, the program stably sorts a prefix and keeps its first k positions. A later position must strictly beat the kth prefix value to compete. Equal later values lose on position. The remaining candidates enter a stable descending sort with prefix winners first and later positions in increasing order. Ascending inputs can leave almost every position in contention. Other multi-place queries use a full stable sort.

Each table holds at most 4096 keys. The item budget counts admissions even after eviction, bounding retained dependency links by 4096 times 128 before a reset. Byte usage also depends on integer sizes. Apart from inputs and replies, field state and per-frame scratch space scale with field count and batch length. With ordinary hash behavior the lookup passes are linear in their input lengths, plus callback work, recorded reads and invalidated links. Repeated reads still pay the recording cost. Severe hash collisions can make a bounded batch expensive. Ranking costs at most a full sort in asymptotic order. All tables are local to one call.

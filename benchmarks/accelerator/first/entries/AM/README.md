# Protect repeated batches and delay the dependency index

The first frame applies the edits and evaluates both callbacks once per distinct item, in order of first occurrence. A batch of distinct items already has its answers in position order. A repeated batch expands the results through a lookup, or tuple repetition for a single distinct item. A one-frame job ends here.

## Returning after a burst

The first batch stays available alongside the latest one. A consecutive repeat whose answer is still valid becomes the new protected batch. Several different requests can intervene without displacing it. For each field that differs from the protected state, an undo dictionary retains its value at protection time. Replacing a field with that value removes its entry. This allows a return to the same ordered inputs and field values without comparing full field dictionaries. The test is conservative when an unused field changes.

The burst check starts with items 8, 8, 4, 6, 4 at offset zero. An identical poll follows. Two temporary offsets bring batches of repeated 9s and repeated 3s. The original request returns at offset zero, followed by items 6, 7, 4, 8. Across these six frames the test records calls on 8, 4, 6, 9, 3 and 7. This is a callback count for that trace.

## Reusing part of a batch

If either end of a new request occurs in the previous request, the planner considers indexing. With unchanged fields, it pairs previous items with their computed values. The first effective field edit discards this untracked index. With a partial edit and another frame still to come, it can start a fresh index that records each field read against the item being evaluated. The endpoint test only guides setup. Every cache hit requires an exact integer key and valid state.

A change removes every cached item recorded against the field. If all recorded reads still match, a deterministic score follows the same branches and obtains the same result. The pure second stage must agree too. A new evaluation registers its current dependencies even when its final value stays equal. Old links on other fields may cause extra invalidations. If no keys were removed and the last batch came from this index, that whole batch remains valid. If all keys were removed, the next fresh evaluation skips index construction for that frame.

Ranked requests can reuse the last positions whenever the entire final value tuple agrees. Otherwise the first maximum wins for one slot, and a stable descending sort preserves ascending positions within ties for more slots. All saved replies are immutable tuples. Nothing is kept between jobs.

## Costs and limits

With ordinary hashing and bounded integer costs, grouping and expanding n items take expected linear work plus callbacks. A fresh full sort costs O(n log n). Comparing equal batches can still scan n positions. The two endpoint probes together can scan the preceding batch twice. Each field edit takes a dictionary update plus any invalidations. Each removed link can be charged to an earlier read. Storage includes the returned replies, current fields, undo entries, two batch snapshots, temporary per-frame data and any indexed keys and read links accumulated during the job.

Cheap callbacks on unique items can make grouping a loss. Overlap confined to the middle can delay indexing. One shared endpoint can also trigger an index just before a stream of new keys. Repeated broad invalidation pays for links that see little use, and a repeated interruption can displace a useful protected batch. Very large integers and hash collisions can increase lookup costs.

The checker compares both callback signatures and all reply positions against independent recomputation, including saved answers, ties, empty batches, conditional reads, simultaneous replacements, large signed integers and seeded changes.

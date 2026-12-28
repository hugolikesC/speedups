# Checking one read signature for many keys

Create a stream with `kernel.make(score, post, initial, k, capacity)` and call `stream.apply(items, changes)` on each batch. Use `None` for `initial` on plain maps or a dictionary for watched calculations. With `k=None` the result contains every final value in order. Otherwise it contains the best positions, with earlier positions winning ties even for duplicate keys.

## Shared validation

Replacements update private fields before any answers, even on empty batches. A traced calculation records each field name and value it reads. Keys with the same set of pairs share a group and keep separate final answers. Read order and repetition may differ between keys.

Matching all saved values forces each deterministic calculation to repeat its first read, the next branch and every later read. One successful check therefore covers the group. A failed check forces fresh evaluation of requested keys. Admitted keys move to their new groups. Others may become valid again if fields revert. This requires pure callbacks whose only varying inputs are the key and the watched fields.

A reverse index maps fields to groups. Small edits remove affected keys from a fast lookup table. The removal budget is one eighth of the smaller of the table and batch sizes. On overflow a new token invalidates all checks. Tiny batches then bypass the stale table. Larger ones clear it and restore valid groups on demand, copying at most one batch of entries in bulk.

The transferable idea is separating validation from filling the table. In the hand check, 96 keys read three fields in two orders. After an edit during an empty batch, one requested key checks three values. The next batch of all 96 uses that verdict. Checking those keys separately would compare 288 values.

## Admission and costs

A sample of 48 positions can route an unfamiliar, mostly distinct batch through direct evaluation. A scan that fits leaves one probe key so a reordered repeat can trigger tracing. Post inputs have their own sample and cache. Overflow clears that cache. Crowded mixed batches can use frequency counts to favor repeated keys and residents on ties. Sampling only selects a strategy. Skipping ranking for identical keys requires exact equality across the batch.

With expected constant dictionary operations, warm mapping takes linear work. Add replacements, callbacks, traces, checking or indexing each affected signature and occasional table clears. Counting is linear plus sorting distinct frequency classes. Ranking n positions takes O(n) for a maximum, O(n log k) with a small heap or O(n log n) by stable sorting.

Capacity C covers up to C source keys including the probe and separately C post inputs. With F fields and D total field references across resident signatures, persistent entries take O(F + C + D), where D ≤ F × C. A batch adds O(n) entries for outputs, counts and temporary results. Compacting a shrunken group can also copy its table. Integer sizes and table slack matter. Zero capacity discards all cached results between calls.

Cheap callbacks, changing branches and misleading samples can outweigh reuse. A cold scan can require a second frame to begin caching answers. Run `python3 -B check.py` on Python 3.10+ for direct comparisons and cache invariant checks.

# Lazy composition with replay across bursts

A single frame needs no history. For plain input, two nested maps feed the score directly into the final transformation. With fields, a generator supplies the current dictionary lookup for each score. A small plain batch goes straight through the maps.

For a fresh batch, a strided sample of at most 32 positions checks for duplicates. If any repeat, the code makes an insertion-ordered dictionary of distinct items. Two iterations over its keys stay in step while the mapped results replace the existing values. No keys are added or deleted during that pass. A single itemgetter then gathers the results in the original order, including every duplicate. A sample that misses duplicates can cause extra evaluations without changing the answer.

## Returning work

The previous ordered batch can replay its complete reply. A dictionary of earlier batch replies also handles interruptions. For example, after two identical lists, a short burst of new requests and then the original list, the original ranking remains available if its inputs are still valid.

The per-item index serves a different purpose. For fixed fields the processor saves a directly computed batch and its values without building that index. If a later batch contains a key from the saved sample, the processor can construct the index from those existing results. It never runs a scoring pass just to test a plan. The first, middle and last positions also probe an existing index. On a hit, itemgetter gathers from the index and dictionary misses compute individual answers. An unfamiliar batch can still use the direct path without evicting earlier entries.

## Changing fields

For a watched job with several frames, the processor checks whether any frame supplies replacements. If so, it uses the tracked index for the opening frame. For each tracked score, every field read adds the item to that field's subscriber set. An effective replacement removes all subscribers from the answer index before the next calculation. Repeated reads add one membership. A key that switches branches can remain subscribed to an older field until that field changes. This can discard a valid answer early.

A surviving score has the same read results, so determinism forces the same branch decisions, subsequent reads and final answer. Direct passes in changing jobs never seed the tracked index. An effective update clears whole-batch history if it removed any indexed answer or if the history contains an untracked calculation. A saved sample can still guide a choice, but its old values cannot be reused across changes.

Ranking uses the first maximum for one winner. For more winners, stable descending sorting of positions preserves the earlier position on ties. Replays store the complete final tuple.

## Costs and limits

With ordinary hash costs, mapping, gathering and hashing whole batches take linear work in total positions plus callback work. Each field subscription removed was installed by an earlier read. A large update can invalidate many entries together. Sorting a fresh batch of n positions costs up to O(n log n). Memory includes the fields, cached distinct items, outstanding subscriptions, batch keys and replies, and one deferred batch of values. All state expires when the job returns.

A shared first item can send a mostly new burst through the index. Striding can miss a pattern, and frequent changes to a widely read field can waste tracking work. For cheap unique inputs, sampling and hashing can cost more than a simple loop. Equal intermediate scores from distinct keys receive no separate post cache.

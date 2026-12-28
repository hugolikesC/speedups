# Two saved batches for streams with bursts

Consider a request that repeats with occasional unrelated batches between copies. Replacing the last answer on every request loses the repeat. This loop protects the first saved batch and gives new arrivals a second slot. A match in the second slot promotes it. An exact ordered match against a valid slot reuses the entire reply, including any ranking.

## Paying for an index

For a new batch of 8 to 4,096 positions, the loop checks up to 32 leading keys for repeats. A longer batch needs fewer repeats in that sample to justify trying a dictionary. On this route it computes the two stages once for each distinct key and looks up every position in order. Otherwise it evaluates directly. A single frame needs no history.

A batch evaluated directly can still supply an index later. For a changed order with at least four positions, the second and fourth keys probe a saved batch. Without an index the probe searches the old tuple, skipping it if more than four times as long as the incoming batch. Two hits justify building or using the index. A failed dictionary lookup triggers a search for all missing keys and evaluation of just those keys. Only complete key equality permits reuse. Neither sample makes a correctness decision.

## Field changes

While saving a watched batch, the loop records each field value on its first read. Each score call gets a temporary bound lookup method. Every replacement updates the current fields and the set of disagreements with each saved batch, including on empty frames. A batch is eligible only while this set is empty. Restoring an earlier value can make the old answer usable again.

For a previously evaluated key, equal observed values force the same first read result and then the same branch and next read, through the end of the call. Newly evaluated keys add their own reads to this shared record. A single disagreement suspends the whole group, even if it matters to only one key.

## Ranking and costs

An unchanged sequence of final values preserves the winning positions. For one winner the first maximum wins. When the batch is much larger than k, a strided sample supplies a cutoff. At least k sampled positions reach that value, so discarding strictly lower values is safe. A stable descending sort keeps earlier positions first on ties.

For n positions, mapping and indexing take expected linear work plus callbacks under ordinary hash costs. Index operations can also touch the previous index. Ranking costs at most O(n log n). The two slots each retain at most 4,096 positions and 4,096 indexed keys plus their observed fields. A growing index can briefly reach twice the key limit before being dropped. Larger batches bypass history. Beyond the required replies, temporary storage is linear in batch length plus the fixed index budget and field state.

A repetitive prefix followed by unique keys can pay for an unnecessary index. A burst sharing the probe keys can displace a useful order. Frequent edits to widely read fields can defeat both slots, and many tied values can leave the ranking sort with every position.

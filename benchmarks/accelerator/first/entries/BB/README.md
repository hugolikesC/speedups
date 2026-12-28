# Starting with a short prefix

The processor starts with the current job and no training data. A single batch shorter than twelve positions goes straight through both callbacks. In larger jobs it compares the current order with the previous one. An equal order with unchanged fields can return the previous reply. When all keys in a ranked frame are equal, position alone settles the order.

## Deciding what to retain

For a fresh batch of at least twelve items the processor checks up to sixteen leading keys. If at least a quarter of these positions are duplicates, the first key's next occurrence suggests a possible period. The processor uses a repeated block only after checking the entire tuple against that repetition. For example, a repeating prefix followed by a different last key requires a full lookup or calculation.

A duplicate-rich prefix can also start a dictionary of final results. Two leading keys found among the previous frame's first 256 positions can instead seed the dictionary from those already computed values. Every entry is keyed by the complete integer. A miss evaluates both callbacks. The dictionary clears when a new entry would exceed 256 keys. Field edits discard it before use. A single replacement equal to its old value counts as no change.

## Repeated requests with edits

For eligible repeated orders with field edits, the processor learns the fields read by each block of 32 positions while computing the first edited repeat. Subsequent edits can skip a block when none of its recorded fields was touched. Unchanged replies to earlier reads force the same branches and later reads by determinism. A recalculated block always replaces its read set, even when rounding leaves every final value unchanged.

A changed block can preserve the previous ranking when both its old and new maximum fall strictly below the previous kth score. Any possible tie at that boundary forces selection again. Selection uses the first maximum, a stable heap selection for small k or stable sorting in position order. Copies of a repeated item remain separate positions.

## Costs and limits

The thresholds are heuristics. A misleading prefix can buy a dictionary full of misses. A frequently edited shared field can force every block to run again. Equal tuple comparisons, period validation and copying changed values can still take linear work in the frame length.

For n items, normal dictionary costs and bounded integer operations, a full pass takes linear work plus callback costs. Ranking takes at most O(n log(n + 1)) work. Current-frame scratch space can grow linearly. Beyond the input and returned replies, the processor keeps the field table, at most one previous order and value vector of up to 2048 positions, up to 64 sets of field names and the bounded result dictionary. The name sets can each cover the entire field table. All retained work belongs to this call.

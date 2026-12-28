# Gathering repeated results across changing frames

The processor caches the final integer for a source key. It gathers a frame with a single `tuple(map(get, items))`, where `get` is the bound dictionary lookup. The dictionary's missing-key method calls the scorer and then a separately cached transform. A hit invokes neither callback. Repeated positions remain separate, including when the frame contains more distinct keys than the persistent budget.

## Keeping useful entries through a sweep

The source dictionary may grow temporarily during a frame. Removing entries only after gathering guarantees at most one scorer call per distinct key in that frame. Only an overflow pays for admission decisions.

On overflow, count occurrences in the current frame and the previous frame if still retained. The dictionary's original entries precede all new inserts, so the old prefix identifies surviving residents without a second membership index. A resident seen in either frame adds its saved credit plus one to its count. Untested residents start with four credits. Absent residents lose one credit and drop out when their prior credit is at most two. Keep at most the capacity in descending vote order, rotate the starting point for ties and cap saved credit at eight. Votes only affect eviction.

A checked example starts with four keys and alternates twelve sweeps of 48 fresh keys with returns to the four. At capacity eight the scorer runs 580 times for 628 positions. An eight-entry source cache evicting the least recently used key on every miss would evict all four during every sweep and miss at every position. The admission counts, sorting and copying are extra work.

## Validity and ordering

A watched miss records distinct fields actually read. A changed field removes each dependent answer and that key's other reverse links. If none of a key's previous reads changed, deterministic execution sees the same replies in sequence, takes the same branches and returns the same value. Otherwise the next miss records the new branch even if its answer equals the old one. Overflow rebuilds links for survivors only. The transform depends solely on its integer input and can survive field edits.

A whole reply can be reused when the ordered input is equal and nothing was invalidated. The processor keeps this snapshot only when it fits and every key remains resident. At capacity zero, both memo tables are cleared before returning each reply. Watched field values remain private to the instance.

Ranking uses final values. A single winner is the first maximum. If enough positions share the maximum, successive searches recover its earliest occurrences. Otherwise stable heap selection or stable sorting starts from increasing positions, preserving that order on ties.

## Costs and transfer

For n positions, ordinary gathering takes expected linear dictionary work, plus callbacks and dependency handling for misses. Replacement work includes the changed fields and the links of invalidated keys. On overflow, at most capacity plus n candidates are counted and sorted, requiring up to O(u log u) comparisons for u candidates. Ranking costs up to O(n log n). These bounds assume ordinary hashing and unit-cost integer operations. Large integers and collisions can change those costs.

Persistent storage covers the fields, at most capacity entries in each cache, at most one field link per resident key and field in each direction, and one bounded ordered snapshot. Temporary storage includes the frame values, distinct misses, their field links and any admission or ranking workspace. The transform cache uses recency with a maximum of the smaller of capacity and 2³¹ − 1.

A production runtime can separate bulk lookup from admission in exactly this way. Keep the output of the composed callbacks at the key and collect evidence for retention only under pressure. Rebuilding indexes can dominate on frequent small overflows. A changing working set can leave old entries with excess credit, and cheap one-off calculations can cost less to evaluate directly.

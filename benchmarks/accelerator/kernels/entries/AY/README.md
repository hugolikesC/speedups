# Protecting a working set during scans

Each stream caches final values by source key. A hit avoids both callbacks and a second lookup by intermediate score. The tradeoff is that different keys with the same intermediate score repeat the transformation. A zero capacity stream evaluates two nested maps directly.

## Admission and eviction

A request that hits in full gathers values in input order with itemgetter. For a fully resident frame of length at most capacity, the stream also saves the immutable reply. An identical ordered request can reuse it, including the ranking.

Two sets record residents with zero and one credit. Every other resident has two. A hit recharges the key by removing it from both sets. Batch set subtraction avoids queue movement and skips empty sets entirely. On a miss, a frequency count identifies distinct missing keys. A single use earns zero initial credit and repeated use earns one. Repeated keys get first choice of scarce slots. To find space, inspect up to two queue entries per contested slot, stopping within one turn. Protect requested keys, evict unrequested zeroes and decrement other unrequested entries. Move survivors to the back. Excess results stay in a temporary lookup table.

A separate admission budget limits how often scans can age the queue. Let t be the smaller of frame length and capacity. Start with t units and cap the balance at capacity. A counted miss earns ceil(t/8) plus three units per position beyond the first occurrence of each missing key. If at least three quarters of positions are distinct misses and the balance cannot cover them, evaluate directly. Oversized rejected demand empties the budget. Accepted demand spends one unit per distinct miss down to zero. Full hits add one per position.

On misses of 64 or more positions with balance below t, probe up to 32 evenly spaced positions first. The same three quarters threshold on sampled distinct misses allows direct evaluation with only sampled hits recharged and ceil(t/8) units earned. For fixed t, after at most eight consecutive sample skips the next miss gets a full count. Sampling controls effort only.

## Correctness

The stream copies the fields. Each admitted calculation records the set of fields actually read. Reverse sets identify every resident affected by a changed value before answering, even on empty frames. Removal unlinks all dependencies. If every previous read still returns the same value, deterministic execution follows the same branches and produces the same result. Reevaluation records any new path. Every invalidation or eviction discards the saved frame. Uncached calculations read current fields directly.

Gathering preserves all occurrences. Ranking traverses positions in ascending order and uses the first maximum, stable heap selection for small k, or stable descending sort. Equal scores therefore keep earlier positions first.

## Costs and limits

For capacity C, F fields and D live dependency edges, persistent storage is O(C + F + D) entries, with D at most CF. Hash tables can retain space from earlier peaks. A frame of n items uses O(n) temporary entries plus invalidation sets and traces. Under ordinary hashing, allow O(n) amortized map work plus callbacks, field replacements, affected subscriber table scans and removed or added edges. Ranking adds O(n) for one winner, O(n log k) for heap selection or O(n log n) for sorting. Large integers add their own arithmetic and hashing costs.

A late miss can repeat most of the gather. Periodic input can mislead the sample. Broad changes can make tracing more expensive than direct evaluation. Even cheap unique keys can incur counting and eviction costs before scans are recognized. The credit sets can transfer independently to any bounded runtime cache with batch lookups and a separate validity check.

# Delay indexing until a job shows repetition

This candidate makes decisions during the first job. It never calls a function just to estimate its cost. Every table belongs to one invocation of `run`.

## One frame

A short frame with different endpoints goes straight through both functions. Otherwise the evaluator counts occurrences of one actual item. It uses the first item for a short frame with matching endpoints and the middle item for larger frames. A repeated probe triggers grouping by exact integer key. After scoring, a separate probe checks for repeated raw scores, so distinct source keys can also share a transformation. Dictionaries preserve first occurrence order. Filling their existing entries and looking up the original keys restores every duplicate to its position.

A single ranked frame with just one distinct key needs no callbacks. All its positions necessarily tie. More generally, the first maximum gives the winner for one requested position. Stable descending sort of positions preserves input order for equal values. A constant result vector takes the first k positions directly.

## Changes during a job

An unchanged request can reuse its last reply when the fields remain equal. For a reordered request with evidence of overlap, the preceding item and result tuples can seed a lookup table without rerunning either stage. An effective field change discards any table lacking field dependencies.

A second option starts an empty table with read tracking when requests overlap, at most half the fields have replacements and at least four frames remain including the current one. Each read registers the computing key in that field's set. A replacement removes every subscribed key before the frame is evaluated. A surviving key has the same replies to its previous reads. Determinism therefore preserves the branch and the result. Recomputing a removed key records the new branch. An obsolete subscription on another field can cause an extra miss, which is safe. The pure transformation can still reuse a result by raw score.

The table is dropped if it loses over half its entries during invalidation, or if a changed request misses at both the middle and last positions. Later overlap can start another table. These probes govern cost only. Actual reuse requires equal keys and valid state. A ranked reply can also be reused when the entire new vector of final scores equals the preceding vector.

## Costs and limits

Counting, grouping and expanding n items take expected linear work under ordinary hashing. Field processing also pays for replacements, actual reads and subscription removals. Each removed subscription was recorded by an earlier read. Ranking can take O(n log n) comparisons. The temporary vectors use linear space. A surviving table can grow to the distinct keys and raw scores seen during its lifetime, plus recorded field and key pairs. Large integers add hashing and comparison costs.

One repeated middle item among otherwise unique inputs can cause unnecessary grouping. Two unrepresentative misses can erase a useful table. Tiny frames with expensive repeated callbacks can lose opportunities on the direct path. Cheap callbacks, changing branches and high turnover can make the bookkeeping more costly than fresh evaluation.

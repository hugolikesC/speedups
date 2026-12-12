# Skew jumps in the versioned JSON log

Each cursor stores one event, a parent pointer and a jump pointer. Appending uses a constant number of pointer operations plus the cost of encoding and hashing the new event. The input log is immutable. The following analysis counts pointer operations separately from byte comparisons.

## Prefix selection

Write w(r) = 2^r − 1 for r ≥ 1. Following jumps from depth n to zero partitions the log into trees of sizes w(r), in nondecreasing order. Only the first two sizes may be equal. This holds for the empty log. Appending either prepends a singleton or fuses the two equal first trees of size w with the new event, giving 2w+1. Fusing exposes the next larger sizes, with a possible equality only at the front. This proves the invariant by induction. It also shows that a jump's length depends only on depth.

A jump always goes to an ancestor. Selecting depth k skips a whole tree if its jump stays at or above k. Otherwise the parent step removes just that tree's first event and exposes its two equal child trees. Every step decreases the depth without passing k, proving exact selection.

For R = floor(log₂(n+1)), at most R+1 trees are present. A partial descent into one tree skips at most one sibling at each level, in addition to the parent step. At most R whole trees precede the partially consumed one. Hence the hop bound is max(R+1, 3R−2) for n > 0. At R ≥ 2 it is exactly 3R−2 in the worst case. The bound depends on total depth. A short backward move can take one parent step per event when the current tree greatly exceeds the requested distance.

For a witness take n = 2^(R+1)−R−1 and k = 1. The jump sizes are 1, 1, 3, 7, …, 2^R−1. Indeed the largest possible total using only smaller sizes is 1 + Σ w(r) for 1 ≤ r < R, which is 2^R−R and falls short of 2^R−1. Removing the largest size leaves the witness for R−1. Selecting depth 1 skips R smaller trees and then consumes two hops per remaining level.

## Shared and equal content

After aligning depths, two nodes have the same jump length. If the jump destinations differ, no node at their depth or any greater depth is shared. Jumping both is safe. If the destinations coincide, a shared node could be closer, so both pointers move one parent step. The first common node therefore has maximum possible shared depth.

For a shared root and fork depth k below the aligned starting depth, this loop follows the same choices as a prefix search to k+1 followed by one parent step. Independently constructed roots can differ by identity. Stopping at depth zero returns the correct count in that case too. Without this guard the earlier implementation stepped through both roots and tried to measure a null pointer. Immutable shallow and deep copies now return the original cursor, which also removes recursive traversal during copying.

Let m be the shorter log length and k the shared depth. If k = m, the entire shorter log agrees. If the next lines differ, the exact common prefix ends at k. Otherwise `common` examines successive blocks of lengths L, 2L, 4L and so on, clipping the last to m. Each block starts a backward comparison at its right end and records each mismatch, so the last mismatch observed in the block is its earliest mismatch. Stop at the first block containing a difference. Each pair of endpoint lookups costs O(log(n+1)) for maximum depth n. Choosing L at least that large lets all completed blocks absorb their lookup costs. If d unshared records match before the first difference or the shorter end, the pointer work is O(log(n+1) + d). The total number of event comparisons is at most m−k. The bytes inspected can dominate the cost for long records. `equal` can reject on length, byte size or digest, but matching metadata still requires checking unshared lines for exact equality. It stops at the first shared ancestor. These operations use constant auxiliary space.

## Reproduction

Run both files with [version_log.py](version_log.py) in their import path.

```sh
python3 test_version_log.py
python3 audit_version_log.py
```

[audit_version_log.py](audit_version_log.py) checks all 8,385 pairs of fork and final depths through 128, plus 2,244 pairs with independently constructed roots. It counts actual Python loop-body executions for the witness depths. The tracing code uses source-line markers, so update the markers if the loops are rewritten. The final two columns use independently rebuilt identical logs.

| R | Depth | Prefix hops | Shared hops | Common backward comparisons | Equal comparisons |
|---:|---:|---:|---:|---:|---:|
| 2 | 5 | 4 | 5 | 4 | 5 |
| 6 | 121 | 16 | 17 | 120 | 121 |
| 8 | 503 | 22 | 23 | 502 | 503 |
| 10 | 2,037 | 28 | 29 | 2,036 | 2,037 |
| 12 | 8,179 | 34 | 35 | 8,178 | 8,179 |

[test_version_log.py](test_version_log.py) also compares 540 randomized changes against a flat list of encoded events with independent ancestry identifiers. It includes an 8,193-event log, truncation, stale bases, malformed wire data, a large multibyte record, interrupted producers, and a synthetic collision in the metadata prefilter.

The test suite passed on CPython 3.13.18, 3.14.8 and 3.15.3. Python's 3.10 grammar check also passed. A 3.10 runtime was unavailable for direct execution. Runtime limits on JSON nesting and integer digit counts can still affect which events can be encoded. The restored byte limit counts the final encoded log, including any retained prefix.

# Sharing cycle powers across starting states

`candidate.make(base, items, scan, join, identity, width=128, states=1)` implements the four trusted operations of the interval interface. It uses its own caches. The base argument allows the same caller to test different implementations. The scanner must satisfy the split law at absolute offsets, and the associative join must have the supplied two-sided identity. Items and contributions can be unhashable. Only position, count and state numbers serve as lookup keys.

## Repeating one position

A fixed item at a fixed offset defines a function on S states. A run longer than S must reach a cycle. Follow its actual transitions until a state repeats or the path reaches a previously classified state. Retain one complete lap and the ordered prefixes of that lap from a chosen anchor. For a new path leading to the anchor, work backward, prepending each transition to the known suffix. Other entry points on the same cycle acquire routes only as needed.

A long answer concatenates the path to the anchor, whole laps and the remaining prefix. For example, on the cycle A → B → C → A, eight visits from B with anchor A use B → C → A followed by two laps from A. The prefix determines the final state. This fixed orientation matters when the contribution of a rotated lap differs. All starts reaching this anchor can use the same repeated squares of the lap. Each cycle also retains up to 16 recent lap counts and their results.

For count c greater than S, a cold request costs at most S one-step scans and O(S + log c) joins. A known route needs O(log c) joins at most. Shorter runs can end before their anchor. They use an available route when it fits, otherwise lazy binary lifting on just the requested steps, with O(c) cold work in the worst case. A standalone first visit needs no orbit setup. Costs here count operations on compact contributions. Retaining every prefix of a growing sequence can take quadratic space in the cycle length.

## Editable ranges and mixed use

Empty ranges and zero repetitions preserve state and return the identity. Range misses shorter than two blocks go straight to the scanner. Longer misses also scan directly until their cumulative lengths reach the array length. Subsequent long misses use a lazy ordered tree. Each node stores one answer and, if needed, its incoming state. On a state conflict, descend the left branch first. At each level a right sibling with matching state can be reused. A conflicting right sibling takes one contiguous scan. This allows early state convergence to preserve suffix work, while persistently different states can still require the entire range.

Edits are applied in order to a private list copied on first use. An identical object can be skipped. Each changed position loses its repetition tables. Each affected block loses its path to the root. A cached parent always has its present children installed, so invalidation can stop at a missing node. Changing at least half the blocks resets range admission. Actual changes clear both exact reply caches. `clear()` releases all summaries and admission data without changing the items.

There are O(B) tree slots for B blocks. Exact caches hold up to 1,024 ranges and 2,048 runs. When stored one-step entries exceed max(4,096, 4S), only the active position's tables survive. Each reached state has at most 63 lifting levels, and each cycle at most 63 squares. Table retirement costs work proportional to released entries. Cold, mixed or frequently edited streams can pay setup repeatedly.

## Checks and limits

Run `python3 -B check.py path/to/interval.py`. A 127-state cycle emits ordered moments. The first run of 2⁶² − 1 visits takes 127 scans for both engines, with 189 candidate joins and 7,166 reference joins. Across all 127 starts the count decreases by the starting state, so most calls share a lap count. Total joins are 578 and 15,053 respectively. Other exponents can reduce reuse.

On 64 full queries whose states converge after one item, the candidate hands 3,040 items to the scanner versus 65,536 for direct replay. On a cold pair of lengths 512 and 511 it processes all 1,023 items with 17 scans and 15 joins versus two scans and no joins directly. These counts exclude dispatch, dictionary work, slicing and storage costs.

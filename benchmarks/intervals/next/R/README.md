# One ordered product for every starting point on a cycle

Use `candidate.make` with the trusted interval interface. The evaluator handles editable range queries and repetitions without inspecting items or contributions. It accepts the original class for compatibility and uses its own implementation. It relies on deterministic scans, the split law, an associative join with a two-sided identity and immutable values.

## Repeated transitions

At a fixed position, scanning one item always takes a given state to the same successor and emits the same contribution. Following the edges until a state repeats identifies a path into a cycle. Another path reaching a known state can use its existing route. The evaluator shares one ordered cycle product across every entrance to that cycle.

For a cycle with contributions X, Y, Z, nine steps starting at Y emit YZ, then two copies of XYZ, then X. The suffix comes first and the prefix comes last. Rotating an opaque product directly would be unsafe. The evaluator stores the entry state and ordered product for each path to the cycle, builds cycle prefixes once and extends suffixes on demand. Short walks that end before the cut can use binary jumps.

A walk of at least S steps among S states guarantees a repeated state. For a shorter request the engine also probes if the count is at least 16 and at least twice the number of known edges at that position. A failed probe leaves all its step results available for binary jumps. It must at least double the known edge count.

An initially empty long walk with D reachable states and count C at least S needs D single-item scans and O(D + log C) joins. Subsequent complete turns use powers of the same product. For frequently requested large exponents, four-bit groups at each position share products. A digit is built from the same powers as ordinary binary expansion, preserving order.

## Exact reuse after edits

If joining a power to itself returns that very object, the product for 2m turns equals the product for m. Associativity then makes m a period for every exponent from m onward. If the square is the identity object, 2m is a period from zero. Equal values in different objects need no special handling.

Two consecutive uncached long ranges that overlap admit a lazy tree. Edits remove affected repetition graphs and invalidate all incoming states on changed block paths. The last join keeps references to its two operands. If both return unchanged by identity, its contribution is still valid. The right child's newly computed final state is always used. Dense changes discard the tree. Empty ranges and zero repeats return the supplied identity.

## Checks and limits

Run `python3 -B check.py PATH_TO_INTERVAL_PY` with Python 3.10 or later. Checks include all 27 directed successor maps on three states, merging tails, saved replies, noncommuting affine actions, absolute offsets, opaque unhashable objects, duplicate edits and counts through 2⁶³ − 1.

The counts below are items passed to scans and calls to join. The first two rows use a three-step path into a 29-state cycle with 2⁶¹ − 1 visits per request. The second includes the first.

| Case | Interval items | Candidate items | Interval joins | Candidate joins |
| --- | ---: | ---: | ---: | ---: |
| First start | 32 | 32 | 1,767 | 115 |
| All 32 starts | 32 | 32 | 3,840 | 229 |
| 160 different 60-bit counts on a self-loop | 1 | 1 | 4,830 | 2,548 |
| Final edit preserving a leaf minimum | 8 | 8 | 6 | 0 |
| 20 shrinking ranges with alternating states | 3,202 | 3,202 | 243 | 224 |
| Eight disjoint windows | 768 | 768 | 0 | 0 |
| Two range lengths from 40 distinct states | 21,108 | 22,200 | 5,393 | 5,509 |

The last case loses on both counts. Wider spans have room for more starting states because a hit can skip more work. Small spans under heavy state churn can exhaust their reserve. Across B blocks, each depth divides a share of 8,192 extra slots in proportion to span length, rounding up per node. Additional state storage is O(B + 8192).

Probing paths, building tables and retaining objects can outweigh avoided joins, especially with cheap arithmetic. The engine keeps up to 128 position graphs, 128 exact replies per graph and 128 exact range replies. Each graph has up to 63 jump levels per state. Each cycle keeps up to 63 squares, 64 cached powers and 240 digit products. These bounds count entries. Materialized strings can consume far more memory, including quadratic storage for growing prefixes.

# Certify a decisive suffix before composing event blocks

The kernel returns the final state of each finite-table history in input order. Its dispatch plan first looks for histories whose final events determine the answer. It charges the construction of larger transition tables only to the histories still requiring a forward pass. This matters when a batch mixes frequent resets, gradual convergence and streams that retain their starting state.

## Deciding a history from its end

Let T be the total event count and L the number of events in histories of length at least 128. For T at least twice the alphabet size plus 64, one traversal of the alphabet classifies constant rows. Comparing a row with itself shifted by one checks every neighboring pair for equality. If a constant row occurs in the last eighth of a history, rounded up, its output is independent of the entire preceding input. The kernel takes the latest such reset and executes only the remaining tail.

When the transition table has at most L/4 entries, the same traversal tests two further properties. Each property can be abandoned on its first counterexample.

* If every row is a permutation, so is every composition. With more than one state, no suffix can force a single result, so the kernel skips convergence probes.
* If each row is nondecreasing or nonincreasing, the composite is monotone in one direction, even if the individual directions differ. Its extreme values occur at the two endpoints of the state range. Equal endpoint results prove the composite is constant.

For other unresolved histories of length n at least 128, the kernel tries suffix lengths 8, 32, 128 and successive factors of four up to n/16. Unequal endpoint results rule out that suffix. Without a monotonicity certificate, equal endpoints are only a reason to check further. For example, the row `[0, 1, 0]` preserves state 1 through any positive number of repetitions despite mapping both endpoints to 0.

The exact check starts with every state. At each event it maps the current set and retains one copy of each destination, using the step number as a visitation stamp. In-place compaction is safe because the number of distinct outputs never exceeds the number of inputs already consumed. By induction the set is exactly the image of the steps processed so far. Once it has one member all continuations agree, so the endpoint result already computed for the full suffix is correct. An exhausted budget simply leaves the history for forward execution.

For a small example, a four-level indicator has a raise event `[1, 2, 3, 3]` and a reverse event `[3, 2, 1, 0]`. Neither resets the indicator. Three final raises force state 3. In a 256-event history over those two rows, the first eight-event probe proves the answer with 16 transition evaluations after classification.

## Forward dispatch

Let P and Q count complete pairs and complete quartets in the remaining histories, without crossing a history boundary. A pair table is built if its S times A² entries fit in 16 KiB and number at most P/6. It maps state x to `table[b][table[a][x]]` in row `a*A+b`. Applying the same construction to pair rows yields a quartet table, subject to a second 16 KiB cap, at most Q/3 entries and at most 256 pair symbols.

The quartet index uses two small integer multiplications. Four bytes are assembled explicitly with the first in the low byte. Multiplication by `1 + 256*A` puts the two pair indices in bytes one and three, numbering from zero. No partial byte sum exceeds A² minus one, so there is no carry between bytes. After moving these values to the low bytes of two 16-bit fields, multiplication by `1 + 65536*A²` combines them in the high field of the low 32 bits. The resulting index is less than A⁴. For alphabet size three the events `2, 0, 1, 2` give pair indices 6 and 5 and quartet index 59. Only complete groups are read, followed by a pair or one final event where needed. This encoding requires no alignment or native byte order.

With no pair table, groups of four histories advance independently to their shortest length. Ordinary scalar walks finish their tails and any remaining histories. All forward paths retain the original event order within each history. Empty histories copy their starts, and a one-state machine always returns zero.

## Work and limits

The two endpoint probes together cost at most n/6 transitions by the geometric series bound. All exact checks together have a budget of n/4 state visits per history, including the first set of S at each attempt. The first set pays for clearing its stamp array. A failed reset search examines at most the final eighth rounded up. Each composed entry uses two prior table reads. Each of the two composition tables has at most one entry per twelve unresolved events. For example, 16,384 unresolved events in one history with four states and a four-symbol alphabet allow 64 pair entries, 1024 quartet entries and 4096 dependent forward lookups.

Overall work is bounded by O(A S + T + H). With four-byte unsigned integers and eight-byte pointers, all fixed arrays together use 36 KiB, even counting arrays in disjoint scopes and helpers at once. The remaining locals are scalars. There is no recursion, allocation or state retained across calls.

Late resets, ordered counters and small alphabets offer different opportunities to remove work. A reset just outside the search window may be missed. An unordered suffix can keep several states alive or repeatedly fool the endpoint filter. Table setup, larger working sets and block indexing may cost more than direct traversal. Uneven history lengths reduce the interleaved portion. Repeated input pointers are allowed and each history is evaluated with its own start.

## Checks

Build with `clang -std=c11 -Wall -Wextra -Werror -O2 kernel.c check.c -o check` and run `./check`. The differential check compares all answers with a scalar traversal and checks output guards. It covers all binary maps on two and three states, every binary word through length five for the two-state maps, aliased inputs, repeated histories, both monotone directions, false endpoint collisions, budget exhaustion, reset boundaries, packed indices, uneven tails and maximum dimensions. The same checks passed at both optimization levels O2 and O3 across 787 calls and 8306 histories.

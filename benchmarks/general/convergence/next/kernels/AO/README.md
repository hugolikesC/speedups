# Certifying a common final state before decoding event histories

A state machine can forget its starting state even when no individual event resets it. For example, take three states and two transition rows `P = (0, 1, 1)` and `Q = (2, 2, 0)`. After P the state is either 0 or 1. Q sends both to 2. A history ending in P then Q therefore returns 2 regardless of its prefix.

The C11 kernel uses that observation when replaying batches of immutable histories over one transition table. It writes one final state per history in input order. A replay viewer or a batch of workflow status queries could use this approach when intermediate states are unnecessary.

## Removing prefixes

A constant row erases the entire earlier history. The kernel checks neighboring entries for equality, with an endpoint check for early rejection. For fewer than A + 4H events it skips this classification. If all rows are constant only the last event of a nonempty history matters. With several reset symbols it skips groups of four bytes whose reset flags are all zero.

For a single reset symbol, the backward search copies eight valid bytes into an unsigned word with `memcpy`. Exclusive OR with eight copies of the symbol makes each matching byte zero. Subtracting one in each byte position, then checking for a high bit that was previously clear, detects the presence of a zero byte. With no zero there is no borrow between bytes. With a zero the least significant zero byte necessarily borrows. A scalar backward scan resolves the exact position, so the word test needs no byte-order convention. Partial words are scanned one byte at a time.

The state after the last reset is the constant row's first value. An empty remainder needs no more work. A history without such a cut retains its supplied start.

## Sharing suffix paths

For S states, let K be the smaller of 128 and 2S + 8. If the remaining length n is at least 4K + 2S, try the last K events from every possible entering state. The first walk records its final answer and marks the state reached at each depth. A later walk can stop as soon as it encounters a mark at the same depth. It then faces exactly the same remaining events from exactly the same state.

Inductively, every mark left by a completed walk leads to the first answer. A walk may write its own marks immediately because it never revisits a depth. If it reaches an unseen terminal state, the proof fails. A walk starts only if at least K transitions remain in a budget of floor(n/2), and is charged only for steps taken. Either disagreement or insufficient budget leaves the original remainder for exact decoding. A successful proof covers every possible state at the suffix boundary. A distinct nonzero byte tag for each history isolates even abandoned marks.

In one check with 256 states, the first event of the 128-event suffix maps states to their parity. The second merges 0 and 1. The first walk takes 128 transitions, the second takes two and the other 254 take one each. That is 384 transition evaluations for the proof. This count excludes reset classification, mark initialization and bookkeeping.

## Decoding unresolved histories

Remainders shorter than 32 events use the scalar loop. For R pending events the kernel budgets at most min(32,768, floor(R/4)) bytes for composed rows, reusing the storage for marks. If A²S bytes fit, the entry for symbols a then b and state x is `table[b][table[a][x]]`. If the pair table and another A⁴S bytes fit together, composing two such pairs gives the four-event rows. Base-A indexing preserves the order of the symbols. Composition is exactly equivalent to applying the represented events sequentially.

Four independent histories advance to the end of the shortest remaining length. Only complete groups are decoded together. A scalar loop handles leftover bytes. Completed lanes write their original result slots and are replaced from the end of the pending list. Processing removals in descending lane order ensures that no replacement is advanced twice in one round. Each round completes at least one history. The final one to three lanes use the same maps independently.

## Bounds and limitations

For N input events, classification costs at most O(AS), reset searches and suffix trials cost O(N), and map construction is bounded by R/4 entries. Initializing K times S marks occurs at most once per call. The trial length condition bounds that initialization by 64N. Total work is O(AS + H + N). All loads respect row and history lengths. Inputs can share storage. No state survives the call.

The main arrays occupy 32,768 scratch bytes, 256 reset flags, 128 lane records and four temporary unsigned states. With 24-byte lane records and four-byte unsigned integers these occupy 36,112 bytes combined. The remaining locals and nonrecursive helpers use scalar storage.

Permutations cannot coalesce. A long synchronizing word can exceed the probe window or its budget. A reset that exists in the table but never occurs adds a backward scan. Large alphabets may prevent composition, and map setup or indexing may outweigh the reduction in dependent lookups. The size cutoffs are heuristics.

The differential checker links separately against the kernel. It compares with scalar replay and verifies output guards. Cases include every binary two-state table and words through length five, every byte as a sole reset, delayed convergence and disagreement, aliased inputs, uneven lane lengths, empty inputs, maximum batches and both sides of the pair-table size limit.

# Finding a short suffix that determines the final state

A history of events acts on a finite set of states. Each event supplies one table row, mapping the current state to the next. If a suffix sends every possible incoming state to the same final state, the entire prefix can be skipped. This can happen even when no individual event resets the machine.

For example, take these two rows on six states.

| Event | 0 | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| X | 0 | 1 | 0 | 1 | 0 | 1 |
| Y | 2 | 2 | 2 | 3 | 4 | 5 |

After X the only possible states are 0 and 1. Y sends both to 2. Every history ending in XY therefore ends in state 2. This kind of convergence can arise in a display controller when one command clears the selected item and another closes the panel. The method requires only fixed transitions and observable final states. It cannot discard a prefix if the application also needs intermediate outputs.

## Choosing and checking a suffix

The kernel makes no preliminary pass to count events. For each symbol first encountered during a backward search, it examines its row from alternating ends, keeping up to four distinct outputs. Finding a fifth stops the search and marks the sample as incomplete. A constant row can also be recognized by equality of the row and its one-byte shift over their common length.

Histories shorter than 64 events go directly to replay. For length n the search looks back 4, 16, 64 and successively four times as many events, clipping the final depth at `floor(n/32)`. In each new band it chooses the smallest observed image size, treating incomplete images as size five and preferring the earlier position on ties. A constant row settles the incoming state immediately. When few symbols could still be constant, a final scan for just such a row can extend to `floor(n/4)`.

The kernel advances four sample states from the chosen row through the rest of the history. Repeated slots fill a sample of fewer than four. Disagreement rules out that cut. Agreement proves the result when the sample covered the row's entire image.

For an incomplete sample, agreement only triggers verification. Start with all S states and apply the candidate suffix in order, dropping duplicate states after each event. This computes the exact image by induction. Within each step the write index cannot pass the current read index, so the live set can be updated in place. A per-step mark distinguishes previously emitted states. Once the set has one member, the remaining deterministic events preserve agreement, and the already computed sample output is correct. Running out of verification credit abandons the attempt.

Each final symbol has room for one proven suffix in the current call. A later history can reuse its result only after a length check and exact byte comparison of the entire suffix. Differing starts and unrelated prefixes are harmless. A missed cut or a displaced entry costs work but cannot change an answer.

## Replay and bounds

Unresolved histories run in four independent lanes. Each round consumes as many events as the shortest active lane has left, then refills finished lanes. Fewer than four remaining lanes finish separately. When the pair table fits in 16,384 bytes and has at most one entry per twelve unresolved events, the kernel builds all two-event maps. Entry `(a,b,s)` equals `table[b][table[a][s]]`. Adjacent pairs and the single leftover event of an odd round therefore preserve order, including across lane refills. Empty histories retain their starts. A one-state machine always returns zero.

Let N be the sum of history lengths. Row descriptions take at most O(A S) work for alphabet size A. Each history compares at most n cached bytes. The sum of probe depths is at most seven thirds of the depth limit, including a clipped final band. Verification charges every state transition against a shared allowance of `floor(n/4)` for that history. Every verification attempt can pay for its first S transitions, which also bounds its initialization cost. Across the call there are at most 65,536 verification steps, so the 32-bit marks cannot wrap. Pair setup and replay are linear in unresolved input. Total work is O(A S + N + H) for H histories.

Storage is local to the call. With four-byte unsigned integers and eight-byte pointers the fixed arrays and image data occupy about 20 KiB including the 16 KiB pair buffer and the 256-byte verification set. Only fixed-size scalar locals and nonrecursive call frames remain. Inputs can share storage. Event and row accesses use their declared lengths.

## What the checks cover

The two-row example appears in the tests with 32 separate histories of length 1,024. The first search inspects four tail symbols, describes both rows and applies Y to four sample slots. The next 31 histories each compare a two-byte suffix. Direct replay visits 32,768 events. This comparison omits setup, bookkeeping and output costs.

Permutations defeat convergence. Rare resets can fall outside the search, a fifth state can disagree with all four samples, and verification can exhaust its allowance before a true merge. A small batch can pay more for row inspection than it saves. Pair construction and indexing also have costs even when the entries fit.

The independent C checker covers every binary two-state table and word through length five, every binary three-state table with four-event tails after a fixed prefix, deceptive agreement, insufficient credit, rare resets, aliased inputs, uneven lengths, empty histories and the maximum batch extent. It compares each output with a serial loop and checks guard bytes around the result.

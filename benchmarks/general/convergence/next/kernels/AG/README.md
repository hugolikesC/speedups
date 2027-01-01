# Recognizing reset words in finite event histories

Each event selects a row of a deterministic state table. The byte at the
current state gives the next state. When only the final state matters,
a short sequence that maps every possible entering state to the same
state makes the entire earlier history irrelevant. Such a sequence is a
reset word. This can occur in event logs, process controllers and parsers
even when no individual event has that property.

For example, consider four states numbered 0 through 3. Event A uses
`(0, 1, 0, 1)` and event B uses `(2, 2, 0, 3)`. After A the only possibilities
are 0 and 1. B maps both to 2. Any history containing AB can resume at
state 2 immediately after that occurrence. Reversing the events would
invalidate the argument.

## Testing short words

The kernel handles empty batches, one-state machines and empty histories
directly. For a history of length n at least 32, equality of all entries
in the last row suffices. Comparing the first S − 1 bytes with the last
S − 1 verifies equality between every pair of neighbors.

When n is at least 48 and at least S, search backward from the end in
eight-event windows, shifting four events each time. Every factor of
length at most five inside the searched region lies entirely within at
least one tested window. A window containing a reset word is itself a
reset word, since all continuations from the common state agree.

Two trial starts, 0 and S − 1, can disprove a reset. If their outputs
agree, a constant row anywhere in the word suffices to prove the reset.
For S above eight the kernel checks for this shortcut. Without that
proof the kernel checks all remaining starts. Only a verified constant
output permits skipping the prefix. Events after the window are then
applied in order.

A call-local cache records 128 positive or negative decisions. An
eight-byte copy into an unsigned integer gives an exact key even for
unaligned input. Multiplication selects a slot. The full key must
match before reuse, so a collision can only cause more work. One test
uses 128 histories of 2,048 events with the same last eight events
ending in AB. The first word check applies eight transitions to each
of four states. The next 127 checks use that verdict. This count omits
the last-row tests, key loads, cache work and output.

## Longer resets

A counter can require many events to saturate. If the short search fails,
for S greater than two the kernel can test a longer suffix. Its length L
is the smaller of 256 and the integer part of n divided by (32 + 2S).
Only lengths above eight are attempted.

Record the trajectory from state zero over this suffix. For each other
start, follow its trajectory while replacing the saved path up to the
first equal state at the same step. From there the deterministic remaining
events give the same future. The retained tail is therefore valid for
the new start as well. Inductively the array always describes the latest
verified trajectory when the next start begins. Failure to meet even at
the final step disproves a constant result. All failed probes leave the
original initial state and event sequence available for full evaluation.

## Exact fallback and bounds

For unresolved histories totaling W events, construct a two-event table
only if its A²S entries fit in 16,384 bytes and number at most W/8.
Entry (a, b, x) applies b to the result of a at x. Replacing consecutive
pairs preserves order. Single events handle odd tails. Four independent
histories advance together up to the shortest remaining length. Finished
lanes are removed in reverse order so each of the four old lanes gets
exactly one length update. Original indices select the result slots.
Every round finishes at least one history. Up to three final histories
are completed separately.

The short search starts with K = 1 + floor(n/128) credits. Each window
costs one, and a fresh pilot agreement charges another S, stopping at
zero. Even the last partially charged check leaves total full-check
work bounded by O(K + S). The earliest probe reaches at most
8 + 4 floor(n/128) bytes back, within the history. Longer verification
takes at most SL transitions, below n/2. Work including construction
and fallback is linear in the total events plus the history count with
the stated bounds. The fixed arrays across all call paths total at
most 18,944 bytes with four-byte unsigned indices, plus scalar locals.
There is no recursion, heap allocation or retained state.

These budgets are heuristics. Distant or longer reset words can escape
detection. Permutations can pay for unsuccessful tests before full
evaluation. A near-reset with one exceptional state can require a long
verification. Pair-table construction, address arithmetic and lane
refills can outweigh saved lookups. Changing the machine mid-history or
requesting intermediate outputs would require different reasoning.

## Checks

Link `check.c` and `kernel.c` as separate C11 translation units. The
checks compare against a chronological scan and inspect output guard
bytes. They cover all 729 two-event tables on three states, staggered
lengths, five-event resets at different offsets, repeated and changing
machines, pilot agreement with an exceptional state, exact maximum
lengths, aliased inputs, empty histories and empty batches.

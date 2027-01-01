# Compressing state paths in event histories

A history applies one finite transition table row per event. Only its final
state is observable. Two paths that reach the same state with the same
events still to consume have identical exits. The kernel uses this fact
to certify a common exit through a short suffix and to skip cycles inside
repeated event sequences. All scratch space belongs to the call.

These conditions can arise in a display controller receiving repeated
button events, a document scanner returning to a common state at a
delimiter, or a scheduler replaying a sequence of idle ticks. Neither
condition is required for correctness.

## Certifying a suffix

For histories with at least 128 events and more than one event type, try
the last k events, where k is the smaller of 64 and the length divided
by 32, rounded down. Send states 0 and S−1 through this suffix together.
If they never meet, the suffix has different possible exits. If they meet,
finish their common path once. That proves the exit for the two probes.
It also proves the exit for every state if there are only two states or
if the row where they met is constant. Comparing its first S−1 entries
with its last S−1 entries checks every adjacent pair.

Otherwise try each remaining entry state. A bit in the mask for state x
records reaching x just after suffix event j. If an earlier path has
already visited that same pair, its verified continuation suffices. A
path cannot encounter its own marks because j increases strictly. If an
entry reaches a different exit, discard the whole proof. The same applies
when the budget of one quarter of the history length in additional
transitions runs out.

Induction over the completed paths therefore proves that a successful
check covers every possible state at the suffix boundary. The prefix may
then be ignored. An unsuccessful check leaves the original start and
history intact for normal evaluation.

## Compressing a repeated word

With only one event type the entire stream repeats the same symbol.
Otherwise short samples at the ends and in the middle can suggest a
period d of 1 through 16 bytes. The samples choose where to try compression.
Every extension of a candidate span checks eight actual bytes against
the bytes d positions earlier. Equality proves periodicity by induction
even when the compared ranges overlap. Only complete copies are consumed
by the cycle rule. When fewer than two copies are available the kernel
walks eight events directly. Short remaining tails are walked in order.

Let F be the transition composed from the d events in one word. Let x_k
be the state after k copies. If x_k equals x_p for p less than k, then
determinism gives x_(k+i) = x_(p+i) for every nonnegative i. The answer
after c copies is the saved state at index

```
p + (c - k) % (k - p)
```

The inverse array gives a candidate earlier index. An index must be
smaller than k and the saved path must contain the current state there.
Both conditions are needed because the inverse is reused across runs.
Every state encountered in this run has its own valid inverse until the
first repeat. At most S distinct states can be appended, so even at
S = 256 the largest stored index is 255.

For example, one event with row `{1, 2, 1}` takes state 0 through
0, 1, 2, 1. After three events state 1 has returned with period two.
For a history of 25 copies, the remaining 22 leave the result at 1.
Only three transitions are evaluated in this example.

## Remaining histories and costs

A single-state table always returns zero. Histories shorter than 24
events use a direct walk. For remaining histories without a selected
period, four independent lanes advance by the shortest remaining length.
Each lane preserves its original index, exact position and current state.
At least one lane finishes per round. Compaction only writes at or before
the slot being read. Fewer than four remaining histories finish serially.
Empty histories retain their starts.

For length n, a failed suffix test adds at most 2k plus floor(n/4)
transition evaluations. The following walk uses at most n transitions.
A verified run of c words uses at most d times min(c, S) transitions,
plus the comparisons that establish its length. Each successful eight-byte
comparison can be charged to eight consumed bytes. There is at most one
failed extension per iteration consuming at least eight bytes. The
constant-row check reads at most S entries per compared range. Sampling
uses at most 18 fixed-size comparisons. With the bounded table dimensions
the overall work is linear in the sum of lengths plus the history count.

The largest scratch arrays are 256 masks of 64 bits, two arrays of 256
bytes for a run, two arrays of 128 unsigned indices and four lanes.
Even counting both alternative workspaces together, the arrays occupy
3620 bytes with four-byte unsigned integers and eight-byte pointers.
There is no dynamic allocation, recursion, dependence on alignment beyond the
argument types, or read past a complete range.

A permutation table can defeat the suffix proof. A repeat outside the
sample, or convergence earlier than the probe window, can go unnoticed.
A misleading sample can select serial comparisons for irregular data.
Short runs may end before a cycle is found. Each of these costs can
outweigh the work saved.

## Checks

Compile `kernel.c` and `check.c` as separate C11 translation units and
link them together. The checker compares every output with a direct
walk and verifies guard bytes around the output. It enumerates all
two-symbol tables on one through three states, every start and every
four-event suffix at length 128. Further cases cover mismatched merge
depths, exhausted proof budgets, repeated words of lengths 1 through
16, the full 256-state cycle, irregular lane lengths, exact buffer ends,
aliased input arrays, empty batches and maximum event volume.

The same 854 batches passed at `-O2` and `-O3`, with the entry point
renamed in the latter build. The reference visited 11,346,440
events across 40,521 histories. These totals describe test coverage.

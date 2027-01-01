# Certifying the end of a finite-state history

Each event selects a row of a shared transition table. Starting at the
supplied state, a history applies these rows in order and returns only
its final state. This fits applications such as replaying a bounded
inventory counter or reconstructing a device mode from event logs.
Intermediate outputs would invalidate the shortcut.

The kernel looks for a suffix whose result is independent of the state
entering it. It tests a few states first, then requires a proof before
discarding the prefix. Remaining histories advance in independent lanes.

## Which prefixes can be skipped

A constant row resets every incoming state to its first entry. When the
batch has at least 32 events and at least four events per alphabet entry
on average, inspect each row for constancy. If any qualify, histories of
length at least 16 search backwards over their last quarter, capped at
128 events. A hit supplies the exact state immediately after that event.

For a remaining length n, try suffix lengths 8, 32, 128 and so on, each
at most n/16. Run states 0 and S minus one through that suffix. Different
results rule out a constant map. Equal results trigger the following
checks.

1. Classify each encountered row once per call as monotone or otherwise.
   Both nondecreasing and nonincreasing rows qualify. Their composition
   is monotone in one direction or the other, so every result lies between
   the endpoint results. Equal endpoints then prove constancy.
2. For other compositions, check a middle state if the proof budget
   permits. Divergence rejects the shortcut. Agreement covers the whole
   domain for at most three states.
3. Otherwise start with all states and apply each suffix event to the
   current set. Keep one copy of each output using a per-step stamp.
   The number of outputs written never exceeds the number of inputs
   already read, so compaction in place is safe. Inductively the list
   represents exactly the possible states after each step. Once only
   one remains, all later states coincide and the final endpoint result
   is exact. If the budget runs out, the candidate is abandoned.

For example, consider four states and rows `a = [0,2,0,2]` and
`b = [1,2,1,3]`. Neither is constant. Applying a then b maps the four
states first to the set {0,2} and then to {1}. A 128-event history ending
in `abababab` needs only the last eight events for the probes. The exact
set check reaches a singleton in six table lookups. In contrast, the row
`[0,1,0,3,0]` maps both endpoints and the middle to zero while preserving
states 1 and 3. The full check protects those histories.

## Processing the remainder

Short remainders run directly. Each pending lane records the next unread
byte, remaining length and original result slot. Four lanes advance by
the shortest remaining length among them. Their current states go back
to the same slots. Compaction retains each unfinished lane exactly once
and leaves at least one fewer lane. The last one to three lanes finish
individually. No duplicate work or padding is needed at unequal ends.

Let V be the total pending length and C be S times A squared. When C is
at most 8,192 and V is at least 12C, build a local byte table for ordered
event pairs. Its entry for events a, b and state x is
`table[b][table[a][x]]`. Each pair replaces two consecutive steps with
one dependent lookup. A trailing odd byte uses the original table. No
read crosses a lane boundary. The lane invariant also holds when pairing
changes at a refill. Empty histories retain their starts, and a one-state
table always yields zero.

## Bounds and limitations

For H histories and N events, work is O(H + N + AS). Each row takes at
most two linear inspections for constancy and order. Trial lengths sum
to at most n/12 by the geometric series. At most three probes traverse
each trial. Across trials, exact set updates consume at most floor(n/2)
state transitions per history. Each initialization is covered by its
first S transitions. Step stamps fit in 16 bits since even the largest
trial is at most 4,096 events. Pair setup is bounded by V/12 entries.
Every table and all scratch storage belong to a single call.

The fixed arrays use 128 lane records, 512 flag bytes, 768 bytes for
set checks and 8,192 pair bytes. Even counting both helper arrays together
that is 11,520 bytes on an ABI with 16-byte lane records, plus scalar
locals and call frames. There is no recursion or dynamic allocation.

Permutation tables defeat convergence. Large alphabets can make pair
construction impractical. A nonmonotone table with coinciding sample
outputs can spend its verification allowance in vain. Short batches
can favor a plain loop, and a long isolated survivor leaves too little
independent work for striping. The cutoffs are heuristics.

## Checks

Compile `kernel.c` and `check.c` as separate C11 translation units and
link them together. The checker compares every result with a forward
loop and checks untouched output bytes. It covers all two-event
alphabets on three states, all words through length four for those
tables, unequal lengths, reset boundaries, misleading witnesses, pair
table cutoffs, aliased sources and the maximum batch event count.

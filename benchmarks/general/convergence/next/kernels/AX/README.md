# Skipping event history with a bounded proof of convergence

A display that scrolls within a fixed range and an editor that switches
between modes can both have long input histories. The final position or
mode sometimes depends only on a short suffix. The kernel tests for that
property independently in each history. It can use a suffix even when no
individual event erases all earlier information.

## Contract

Each event is a byte selecting a transition row. The incoming state
indexes that row and the resulting byte is the outgoing state. Only the
final state of each history is observable. There are 1 to 256 states and
1 to 256 event kinds, at most 128 histories, at most 65,536 events per
history and at most 262,144 in a call. Empty histories keep their initial
state. With one state every answer is zero.

Inputs can share storage. Only the separate result array is modified.
An application that needs intermediate notifications, accumulated costs
or external side effects cannot discard events under this contract.

## Testing a suffix

Try the last 4 events, then 16, then 64 and so on while credit permits.
In each window run states zero and S minus one forward together. If they
remain distinct, this window cannot have the same result for every entry
state. When they meet, verify that **all** starting states reach that state
or otherwise find a proven meeting later in the window.

For example, let U map the four states to (1, 2, 3, 3) and let R reverse
their order. Consider a long history ending in U U U R. The endpoint
paths through the three U events are 0, 1, 2, 3 and 3, 3, 3, 3. Each U
is nondecreasing, so every state is now 3. The remaining R gives 0.
The probe used six transition lookups, checked the order of U once and
left one event to replay. No prefix events need to be read.

There are two ways to verify a meeting.

1. Inspect the event rows back from the meeting. A constant row erases
   all earlier distinctions. Otherwise, if every row to the start of
   the window is nondecreasing or nonincreasing, the composition is
   monotone in one direction. All outputs lie between the two endpoint
   outputs. Equal endpoints therefore suffice. For two states these
   endpoints exhaust the domain without inspecting row order. Reuse
   classifications only within this call.
2. If order is unknown or fails, try the exact set of reachable states.
   A row mapping three states to (0, 1, 0) illustrates why this matters.
   Both endpoints agree but state 1 survives. Start with all S states.
   For each event insert each distinct outgoing state once. The resulting
   set is exactly the image of the preceding set, by induction. A per-step
   tag suppresses duplicates. Writing the next list in place is safe because
   each input creates at most one entry, always behind the unread inputs.
   Stop at a singleton, which proves convergence for every possible prefix.

An unsuccessful proof never modifies the history's starting state or
unread interval. A successful proof replaces them with the common state
and the unprocessed tail. This preserves the required final state.

## Replaying what remains

Finish up to four leftover events immediately. Queue longer tails with
their original result indices. If the alphabet has at most 16 symbols
and enough work remains, build a table of ordered pairs. The entry for
events a then b at state x is `table[b][table[a][x]]`. Two four-bit
event codes select the pair. An odd length consumes its first event
normally, so every remaining pair is fully inside its input buffer.

Advance up to four independent histories by the shortest remaining
length in that group. At least one finishes. Save its result at its
original index and fill its slot from the end of the queue. Removing
finished slots in reverse order moves only entries already processed
in this round. Surviving jobs retain their advanced state and position.
The final single job runs directly. Grouping changes no event order.

## Work and storage

Let N be the total input length and H the number of histories.

* A history of length n below 32 goes straight to replay. Otherwise the
  probe allowance is floor(n / 4). After three consecutive unsuccessful
  probed histories, use the larger of 8 and floor(n / 32) until a proof
  succeeds. Either allowance is at most floor(n / 4).
* Each attempted window of width w pays for 2w endpoint evaluations
  before touching its events. The backward classification walk visits
  at most w positions. Each exact image step pays the current set size
  before computing transitions. Its initial S entries also bound the
  tag initialization. Across all histories at most N / 4 speculative
  transition evaluations are possible. A separate allowance of N / 4
  row entries pays S per new row classification. The largest possible
  window is bounded by 8,192 events, so each step tag fits in 16 bits.
* The pair table needs A²S entries. Build it only when this is at most
  16,384 and at most one eighth of the queued event count. Each entry
  uses two transition reads. Replay covers at most N original events.
  Queue maintenance has at most H rounds, giving total work linear in
  N + H plus fixed initialization.

All scratch storage is local and fixed in size. On an ABI with eight-byte
pointers, four-byte unsigned values and 24-byte jobs, the 128 jobs,
16,384 pair bytes, 256 pair pointers, 256 classifications, 256 active
states and 256 two-byte tags total 22,528 bytes even when counted together.
Other locals are a few scalar values, jobs and four lane states. There is
no recursion or dynamic allocation.

Permutation rows preserve distinctions, so probing them spends credit
without shortening a history. A useful suffix can lie beyond the allowance.
Misleading endpoints can require exact set work. Mixed workloads can put
a long converging history immediately after the probing budget shrinks.
Pair construction, extra table accesses and managing uneven jobs can cost
more than a simple loop.

## Verification

Link `check.c` and `kernel.c` as separate C11 translation units. The checker
compares every result against serial evaluation and checks the surrounding
bytes. It exercises all 729 three-state two-symbol machines with all starts
and four-event endings, misleading endpoint meetings, reversing rows,
a late merge across 1,024 events, odd and even lengths, aliases, repeated
and empty inputs, maximum state and alphabet sizes and full-length batches.

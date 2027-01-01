# Certifying that an event suffix determines the final state

Only the final state of each history is observable. If some suffix maps
every possible starting state to one value, the history before that
suffix can be skipped. This can happen without any single reset event.
The implementation needs no annotations on the supplied transition rows.

For example, on states 0 through 4 let U add one with saturation at 4,
D subtract one with saturation at 0, and R reflect x to 4 − x. The
sequence U U R D D takes the initial interval [0, 4] through [1, 4],
[2, 4], [0, 2], [0, 1] and [0, 0]. Any history ending this way ends in
zero. The example illustrates the proof rule. Short inputs use direct
execution.

## Proof before reuse

For a proposed suffix, advance states 0 and S − 1 together until they
meet or reach the end. Distinct final states disprove convergence. Only
a meeting triggers work to validate the shortcut.

* For each event through the meeting, check whether its table row is
  nondecreasing or nonincreasing in state order. A monotone map sends
  every value between two endpoints to a value between their images,
  possibly exchanging their order. Induction keeps every trajectory
  inside the two simulated extremes. Their meeting then forces a single
  state. The remaining events can use arbitrary rows.
* Classification is lazy and local to the call. A row with equal ends
  is constant only if every adjacent pair is equal. Any constant row
  through the meeting proves convergence independently of the rest.
  Once all rows are known monotone, further row checks are unnecessary.
  With two states the probes already enumerate all starts.
* Endpoint equality alone can mislead. The row (0, 1, 0) merges the
  endpoints but preserves state 1. For an unordered prefix, an exact
  fallback starts with every state and propagates the set of distinct
  images through the proposed suffix. At each step a per-state step
  number suppresses duplicates. The output cursor never overtakes unread
  inputs. When only two states remain, following just those two is exact.
  A singleton at any step proves the final answer independent of the
  start. It may occur later than the first endpoint meeting. The original
  endpoint trajectory still produces the right answer when continued
  to the end. Exhausting the work allowance never establishes a proof.

Each last event has room for one proved suffix, represented by a previous
history index and a length. Reuse requires enough input and exact equality
of all suffix bytes. A different prefix and a different starting state
are safe by the proof above. The source answer was finalized before the
entry was stored. The cache expires on return.

## Work and storage

Histories shorter than 128 events bypass probing. For a longer history
of length n, grow suffix lengths by factors of four up to at most n/8.
Two consecutive failed searches reduce the cap to 16 events for the
next two eligible histories. A successful shortcut restores the normal
cap immediately. These choices affect only work.

The sum of attempted lengths is at most n/6. Each probe takes at most
two state transitions per event, including the final single trajectory.
Unordered set propagation has a separate allowance of n/4 transitions
shared by all probes of that history. Its initialization is proportional
to S and occurs only with enough budget for S transitions. Step numbers
are at most 8,192, so 16 bits suffice. One suffix comparison can inspect
up to n bytes. Every distinct event row is classified at most once per
call.

Unproved histories start again from their supplied states. Four
independent chains advance by the shortest remaining length among them.
Completed chains leave the active set and other histories take their
places. Fewer than four remaining histories finish serially. Each
fallback event is consumed once in its original order. Empty histories
keep their input state. A one-state table always returns zero.

For N total events, work is O(N + A S + H + 256), including setup and
fallback. The largest simultaneous arrays and order metadata occupy
1,920 bytes plus 129 unsigned integers and 128 pointers, apart from
padding. With four-byte unsigned integers and eight-byte pointers this
is 3,460 bytes before scalar locals and call frames. The code has no
dynamic allocation, recursion or retained state.

## Example counts and limits

The alternating saturation check uses four histories of length 8,192.
Its two rows add one or two with saturation at 255. The first history
tries 16, 64 and 256 events. The last probe's endpoints meet after 170
events, leaving 86 single transitions. The 500 paired state updates
and 86 single updates give 586 state transitions. There are two row
classifications and three further
256-byte suffix comparisons. Serial evaluation uses 32,768 transitions.
These counts exclude loop control and other bookkeeping. They give no
runtime comparison.

Clamped counters and ordered status updates can have short determining
suffixes. Permutations never merge distinct states. A different state
numbering can obscure monotonicity, and large unordered images can use
up the allowance. In those cases the probes and classification add to
the cost of a direct pass. The method does not produce intermediate
states or accumulated outputs.

## Checks

Link the two C files as separate translation units and run the check
executable. The serial reference checks each result and surrounding
output bytes. Cases include every pair of three-state transition rows
on selected histories, false endpoint agreement, unordered convergence,
reversed order, shared input storage, mixed lengths, empty input, maximum
table dimensions and four maximum-length histories.

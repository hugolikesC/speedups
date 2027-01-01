# Refill independent lanes after checking for a decisive suffix

A finite transition table maps an event and a current state to the next
state. Each history has its own initial state and event bytes. Only its
last state is observable. The index of a history determines its output
position even when several histories share storage.

A serial scan has a dependency at every transition. Independent histories
offer several chains of lookups that a processor can overlap. The useful
lengths may differ considerably, especially after finding resets. This
kernel schedules the remaining work in up to six lanes and refills them
at completion boundaries. It uses ordinary scalar C11 loads.

## Deciding what must run

Let B be the total number of input events. The table scan requires a
history of at least 32 events, at least 8A events overall and at most 4B
table entries. A row is a reset exactly when every adjacent pair agrees.
A reset can map to any state. Search the last min(256, floor(n/8)) bytes
of a length n history backwards for such an event. If found, the only
remaining work is the suffix after it, starting from the reset value.

When the longest history has at least 256 events and the table fits in B
entries, the scan also checks whether each row is nondecreasing or
nonincreasing in the state index. The directions may differ. Their
composition still preserves or reverses order, so the two extreme inputs
bound all outputs.

For unresolved histories, try suffix lengths 16, 64 and 256 up to n/16.
Run states zero and S − 1 through each candidate, recording the path
from zero. Different results reject this candidate. Equal results suffice
if the order check succeeded. Otherwise run each interior state until it
joins the recorded path at the same step. From that step on both paths
read identical events from the same state, so they must end together.
Failure to join rejects the candidate. A budget cutoff abandons the
search and leaves the original history intact.

For example, on states 0, 1, 2, the row (1, 2, 2) applied twice sends
every input to 2. A following (2, 1, 0) sends all three to 0. Any tested
suffix ending in those three events gives the same result. In contrast,
(0, 1, 0) repeated sends both endpoints to 0 but leaves 1 unchanged.
The order check fails, and the interior path prevents a false shortcut.

## Scheduling and correctness

Fewer than 32 remaining events are handled directly. Longer jobs enter
twelve length bins beginning at 32, 64, 128 and successive powers of two
through 65,536. The kernel takes from the largest remaining bin without
sorting jobs within a bin. It advances every active lane by the smallest
remaining length, using a loop with one, two, four or six independent
states. Three or five live jobs use a copy of the first lane in the spare
slot. The copy has enough real events and its result is discarded.

At each boundary a lane stores the exact state after its consumed prefix
and a pointer to its next event. Applying the next common number of
transitions preserves that invariant and stays within every buffer. At
least one job finishes. Its state goes to its original index. Compacting
the survivors and immediately filling vacancies keeps their individual
histories intact. Inputs are read only and no metadata survives a call.

## Work and limits

* Table inspection costs O(SA) when enabled, then SA is at most 4B.
  The reset search examines at most n/8 events per history.
* The geometric suffix lengths sum to less than n/12 for each eligible
  history. Endpoint trials use fewer than n/6 transitions. Interior paths
  share floor(n/8) credits across trials of that history. The last path
  can overrun this allowance by at most n/16 transitions before the
  budget is checked.
* Direct and scheduled work consumes at most B real transitions. Spare
  lanes add at most one transition per three active transitions. At most
  H scheduling rounds are needed. Each job takes at most eleven shifts
  to classify. Total work is O(B + H + 1).
* Fixed arrays hold 134 lane records, 140 unsigned indices and 512 bytes
  for the reset flags and witness path together. With 24-byte lane
  records and four-byte unsigned indices these total 4,288 bytes, plus
  scalar locals and call frames. There is no heap allocation or recursion.

This fits independent final-state queries such as batch document parsing
or control simulations. Emitting intermediate states would invalidate the
suffix shortcuts. Permutations can defeat every trial. Long histories
with a reset just outside the search window can need a full scan.
A single dominant history may have no other lanes to overlap with, and
extra live states can increase register pressure. Uniform lengths leave
less need for refilling. The scheduling and proof work can then cost more
than a simple loop.

## Checks

Compile `kernel.c` and `check.c` as separate C11 translation units and
link them together. The checker compares a direct scan with each returned
byte and verifies surrounding output guards. It covers all binary tables
and words through length five, aliasing, maximum dimensions, ragged
lengths, resets, order reversals, misleading endpoint agreement and a
validation cutoff. The checks passed at both optimization levels O2 and
O3, including a renamed entry point at O3.

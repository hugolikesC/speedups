# Scheduling unequal finite-state histories in four lanes

Each event selects a transition row. The current state indexes that row
to produce the next state. One history therefore has a chain of dependent
loads. Independent histories can expose several such chains to the
processor. With fixed groups of four, one long history can leave three
lanes idle while the next group waits.

This scalar C11 implementation first discards work that provably cannot
affect the final states. It then applies the standard McNaughton
wrap-around schedule to the remaining histories. A lane is a sequence of
ordinary scalar updates. There are no worker threads. This approach applies
to batches such as parser states or equipment mode histories whenever only
the final states are needed.

## Reducing the work before scheduling

A single-state table always gives zero. In other cases, if histories longer
than eight contain at least four events per alphabet symbol in aggregate,
the kernel checks for constant transition rows. Equality of all adjacent
entries proves constancy. If any exist, search backwards through the last
half of each long history, including the middle event for odd lengths.
The first reset found in this direction fixes the state immediately after
that event regardless of the prefix. Keep only the subsequent events.
Histories with at most eight events left are evaluated directly, including
the empty case.

For a remaining length n and S greater than two, the suffix budget d is
the smaller of 128 and the integer part of n divided by 4S. Skip budgets
below two. Run states zero and S−1 through this suffix until they coincide
or run out of events. If they finish differently, the suffix cannot be
constant. Coincidence only permits a full check.

The full check starts with the last row as the suffix map F. Prepending
row R changes the map at state s to F(R(s)). Two alternating buffers
avoid overwriting a map during this composition. Induction gives the exact
final state for every possible entry state. Only a map constant on all S
states can finish the history early. Otherwise the ordinary evaluation
still covers every retained event. The length limits affect opportunities
to skip work and never approximate an answer.

## Packing the remaining histories

Let T be the sum of the remaining scheduled lengths and M their maximum.
A round can advance up to four distinct histories by one event each. At
least M rounds are necessary for the longest chain and at least
ceil(T / 4) for the total work. Use the larger of these bounds as the
lane length L. If T is zero, scheduling is unnecessary.

Fill lanes in input order. If a history of length n cannot fit in the
last r slots of one lane, put its **last** r events there and its first
n−r events at the beginning of the next lane. Since n ≤ L, the prefix
finishes by round n−r ≤ L−r, when the suffix can start. An exact lane
boundary makes no empty piece. At most three boundaries can split
histories because T ≤ 4L.

For example, take five histories of length 12 with no reductions. The
schedule uses 15 rounds. Letters indicate histories and the numbers
give consecutive event counts in each lane.

| Lane | Earlier block | Later block |
| --- | --- | --- |
| 1 | A 12 | B 3 |
| 2 | B 9 | C 6 |
| 3 | C 6 | D 9 |
| 4 | D 3 | E 12 |

The first nine B events finish before its last three begin. With unequal
lengths 128, 12, 12, 12, 120, 12, 12, 12 the same rule needs 128 rounds.
Waiting for each fixed group of four to finish would take 248 rounds.
The round count describes the residual schedule and gives no prediction
of elapsed time.

The inner loop runs until the nearest piece boundary in any active lane.
Each lane processes its events in order. All outgoing states are written
to their own result slots before any next block loads its inputs. The
split inequality ensures two lanes never advance the same history at
once. Thus each piece starts with the correct state, including when two
pieces meet at exactly the same round. Only the final lane can finish
before L. This attains the round bound with no dummy events.

## Costs and limits

For H histories, N original events and A rows of S states the worst-case
work is O(H + N + AS). A suffix test uses at most 2d probe transitions
and S times (d−1) map entries, with at most S−1 adjacent comparisons per
new map. The schedule has at most H+3 pieces. Every block finishes at
least one piece. Each retained scheduled event is evaluated once.

Fixed storage includes 131 pieces, 128 remaining counts, 256 reset flags,
two 256-byte maps, eight lane and event pointers and four lane states.
With eight-byte pointers and four-byte unsigned integers the pieces
occupy 2,096 bytes and these arrays together occupy 3,444 bytes before
scalar locals and compiler frame overhead. There is no allocation or
recursion. All table and event access stays within the supplied lengths.
Only the separate result array is used for state handoffs. Inputs may
overlap and no data persist between calls.

Short histories can spend more work on setup than on transitions.
Permutations cannot converge, an unused reset symbol can trigger a
fruitless reverse search, and late convergence may exceed the budget.
A single dominant chain limits overlap. Uniform lengths already work
well in fixed groups. Register use, memory traffic and branch costs can
outweigh any reduction in idle lanes.

## Checks

Compile and link `kernel.c` and `check.c` as separate C11 translation
units. The checker compares with serial evaluation and checks bytes
around the output. It covers all 7,776 five-history length combinations
from six lengths, overlapping inputs, reset boundaries, false two-state
evidence, multi-event convergence, all 131 pieces, maximum counts and
a full 256-by-256 table. These are correctness checks only.

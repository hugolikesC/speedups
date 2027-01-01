# Composing a history suffix on small transition images

Consider a machine with 256 states encoding two independent 16-way
settings. One event clears the first setting and another clears the
second. Each event still has 16 possible outputs. Together they may
determine the final state regardless of a long preceding history.

The kernel looks for such combinations without assuming any particular
state encoding or ordering. It returns one final state per history.
Earlier states, counts and emitted events are outside this interface.

## A small example

Take four states and these transition rows, indexed from zero.

| Event | State 0 | State 1 | State 2 | State 3 |
| --- | ---: | ---: | ---: | ---: |
| P | 0 | 1 | 0 | 1 |
| Q | 0 | 0 | 2 | 2 |
| R | 1 | 2 | 3 | 0 |

For a history of length 1024 ending in P, Q, R the kernel first considers
the two possible outputs of Q. Applying R maps them to 1 and 3. The
possible outputs of P are 0 and 1. Applying Q maps both to 0, whose
saved final state is 1. This resolves the answer without replaying the
first 1021 events. The proof uses four transition applications and two
saved-map lookups, plus collection of two four-entry images, endpoint
tests and bookkeeping.

## Exact suffix composition

A row's image is the set of distinct states it can produce. The kernel
collects these states on demand using one nonzero stamp per event symbol.
It retains images of size at most 16, except permutations. Encountering
a seventeenth value ends collection. A constant row can also be identified
by comparing all neighboring entries for equality. Matching just the two
ends of a row is insufficient.

Write q for the current anchor position. The invariant is that for every
state y in the image of the row at q, the saved entry for y gives the
final result of processing events strictly after q starting at y. There
is initially no anchor.

To try an earlier anchor p, take each possible output of its row and
apply all intervening events in order. With an existing anchor, apply
the row at q and use the saved entry for its output. Without one, run
through the end of the history. This computes the exact remaining
function on the image at p. All new values are buffered before any old
entry is overwritten. If the values agree, every possible prefix gives
the same result. Otherwise install the new map and continue left.
Skipped rows still participate in the forward evaluations.

On exhaustion of the search budget, replay from the actual initial state
through the anchor, inclusive. Its output belongs to the anchor image by
construction, so the final lookup is defined and exact. With no anchor,
replay the full history. Four pending prefixes advance together up to the
next completion. Each lane follows its own event order, and completed
lanes are removed in reverse slot order. The remaining one to three
prefixes finish individually. Empty histories keep their initial states.

## Work and storage

For history length n below 64 the kernel uses plain replay. Otherwise it
checks the final row for a reset, then spends a budget of floor(n / 8).
Each backward position costs four units. A candidate with k outputs at
distance d from the anchor costs k times d, using the end as the initial
anchor. This bounds the number of transition applications for the candidate.
The extra charge for a newly collected image is its number of inspected
entries, applied after its first opportunity to prove convergence. The
kernel avoids starting such a collection when the state count exceeds n.

There are at most floor(n / 32) backward positions. A singleton may finish
even when its distance exceeds the remaining budget, adding at most
floor(n / 32) + 1 transitions. Across a call, cold collections read at
most A times S entries. Constant checks can inspect entire rows, including
the final row per history. For L total events, work is bounded by
O(L + A S + H S + H), including replay, classification and lookup.
No state persists between calls.

The largest explicitly sized arrays occupy 38800 bytes in total. These are
32768 bytes for saved maps, 4864 for row information, 1024 for positions and
stopping points, 128 for pending indices and 16 for the next image. Only
entries justified by the invariant are read. All other storage consists of
fixed local scalars, pointers and normal call overhead.

## Limits and checks

The method can help event logs with several independently overwritten
settings. It can miss a reset far from the end or one involving only
large images. A small image alone gives no guarantee. For a cold history
of 1024 copies of P, parity persists. The first anchor costs 12 units and
each further anchor costs 6. Twenty anchors consume 126 units. The kernel
performs 40 proof transitions and replays 1004 prefix events, exceeding
the 1024 transitions of a direct loop even before setup. Short histories,
permutations and irregular lane lengths can also favor simpler loops.

The separate C11 checker compares complete result buffers with serial
execution, including guards on both sides. It covers both examples above,
all 729 two-event tables on three states with every four-event tail and
start after a fixed prefix, mixed lengths, overlapping read-only inputs,
an interior exception to equal endpoints and the maximum total event
count. These checks establish functional agreement on the tested inputs.

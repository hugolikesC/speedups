# Replaying an onboard transfer printer

A transit depot needs the current route imprint and remaining paper stock
of each transfer printer after receiving its event log. Each log starts at
a saved checkpoint. Only the final state of each printer is requested, in
the order the logs arrived.

The model uses four route codes and a cassette of 50 paper slips. A state
is 51 times the route code plus the remaining slip count. This gives 204
states, including an empty cassette on each route.

| Event | Effect |
| --- | --- |
| 0 through 3 | Select that route for subsequent transfers. Keep the stock. |
| 4 | Replace the cassette with a full one. Keep the route. |
| 5, 6 or 7 | Feed one, two or three slips respectively, stopping at zero. |

For example, state 57 means route 1 with six slips. Events 6, 3, 4, 7 feed
two slips, select route 3, replace the cassette and feed three slips.
The result is state 200, meaning route 3 with 47 slips. No single event
fixes both parts of the state.

## Workload

The synthetic fleet has 72 logs in mixed order. There are 34 short updates
of 0 to 10 events, 24 batches of 32 to 255 events and 14 archive replays
of 2,600 to 7,200 events. The main line accounts for half the starting
route distribution. Three fifths of checkpoints start with a fresh cassette,
and the rest draw a stock level uniformly from 0 through 50.

Single slips are more common than pairs or triples. Generated feeds are
limited to available stock. The next event after exhaustion replaces the
cassette, and a nearly empty cassette can be replaced early. Route changes
follow runs of ticket issues. These are synthetic operating assumptions.

## Manual implementation

For up to 32 events, replay the supplied table directly. For longer logs,
find the last route selection using four reverse byte searches. Find the
last refill separately. If either is absent, keep that part of the initial
state as the starting value. Count the three feed codes after the refill
and subtract their weighted total, flooring the result at zero. This works
because all changes between refills only decrease stock or leave it alone.

The long path makes up to eight linear byte scans with constant extra
space per log. It uses the specific event and state encoding above. The
cutoff is a heuristic. The model excludes partial refills, route-specific
stock and outstanding print requests. Intermediate states would require
additional work.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
Checks include both seeds, every transition, empty inputs, long repeated
events, mixed histories, the cutoff boundary and saved results.

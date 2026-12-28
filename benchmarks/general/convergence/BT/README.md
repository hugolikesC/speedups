# Closing inventory at a bike rental station

Each history covers one day at a station with 96 docks. The starting
state is the number of bikes available. Event 0 requests a rental and
removes one bike if possible. Event 1 attempts a return and adds one bike
if space remains. Rejected attempts leave inventory unchanged. Neither
event resets the state. Return the closing inventory of every station
day in input order, including unchanged openings for empty days.

For example, open with one bike and receive two rental requests followed
by two returns. The second rental fails, so the station closes with two
bikes. The net change in attempted transactions alone would predict one.

## Traffic

The generator includes empty, nearly empty, nearly full and full openings
and samples other openings uniformly. Each day has six to ten periods.
The morning and evening peaks have 140 to 229 attempts each, with opposing
rental and return biases. Business districts receive more returns in the
morning. Residential districts have the reverse pattern. Other periods
have 36 to 115 attempts with a fresh return probability from 32% to 68%.
The histories omit timestamps, identities and trips between stations.

## Specialist

A direct replay makes one transition lookup per attempt. The specialist
uses the same loop for histories of at most 32 events. For longer ones it
counts returns in blocks of up to 32 events, starting at the end. Rentals
are the remaining events. It tracks the minimum and maximum cumulative
net returns at the sampled suffix boundaries, including the empty suffix.

A difference of at least 96 proves that the retained suffix contains an
interval with at least 96 excess rentals or returns. For excess returns,
even a station starting that interval empty must reach full during it.
Refused rentals can only help. Every update preserves the order of two
possible inventories, so all other starting inventories must be full at
that same point. Excess rentals give the symmetric argument for an empty
station. Earlier records can then be discarded. Sampling only at block
boundaries can miss such an interval without changing the result.

Replay the retained blocks in chronological order. A block can use its
net change directly if the current inventory covers every rental and the
free docks cover every return, even in the least favorable order. A block
with only one event type that fails this test ends at the corresponding
limit. Mixed blocks that fail the test require exact replay.

For M retained attempts the scan and replay take O(M) work and hold at
most one summary per 32 attempts rounded up. Balanced traffic may require
the entire history. Near empty or full, mixed blocks may also incur both
counting and replay. This method assumes unit changes, fixed capacity and
a request for only the final inventory.

Run `python3 -B check.py` with Python 3.10 or later. It verifies both seeds,
all single transitions, empty inputs, block boundaries, long histories and
saved replies against chronological table lookup.

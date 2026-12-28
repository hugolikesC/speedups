# Polling a regional transit delay board

A dispatch screen shows the 12 trips with the greatest predicted delay at
their next timing point. Scores are whole minutes relative to the schedule.
Negative scores mean early service. Trip IDs are fixed positions in the
monitoring window. Every poll returns the complete tuple of leading IDs,
ordered by decreasing delay and then increasing ID.

## Synthetic feed

There are 60 routes with 24 monitored trips each. Initial estimates combine
a shared route delay with variation between trips. Some routes also have
a larger disruption. The board polls every five seconds for five minutes.
Fifteen sectors report in rotation, one every 20 seconds. Each packet
replaces all 96 predictions for its four routes, even when values have
stayed the same. A shift in traffic can change a whole route and individual
trips can gain or lose minutes independently. The other three polls in
each cycle carry no writes.

The generator returns the initial scores, display size and 60 batches.
These counts and frequencies describe a synthetic workload. The board
itself accepts arbitrary valid scores, batch orders and display sizes.

## Manual implementation

`special(initial, k)` copies the scores and groups trip IDs by delay. On
each `apply(batch)`, changed IDs move between sets. The board keeps the
previous reply if every changed trip had both its old and new scores
strictly below the previous last displayed score. Such changes cannot
alter the leaders, but the updated groups are needed if a leader later
drops out. A change at the boundary triggers a fresh selection to handle
ties. The first poll always produces a reply, even with no writes.

Selection sorts the distinct delays in descending order and visits groups
until it has k trips. It sorts IDs within each visited group, including
the entire group at the cutoff. Setup takes linear space and expected
linear work. Each update needs expected constant work per pair before
selection. An empty poll with a saved reply takes constant work. A redraw
can approach a full sort when most scores differ or many trips tie.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
every reply with stable full sorting on seeds 1 and 2 and additional edge
cases. They interleave separate boards and recheck saved replies after
both boards are gone.

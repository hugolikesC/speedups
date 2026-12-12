# Community class notices

Eight community centres publish a weekly programme of twelve classes each.
An editor can change one listing, a centre can revise its registration policy,
and the city can issue a bulletin for the whole board. Subscribers receive
all 96 notices after every update, including polls with no change.

The first West Pier listing from seed 1 shows the price after the grant.

```text
Café conversation
Mon 10:00–11:30 · Hall
$4.95 · 1 seat left
West Pier · Use the main entrance.
```

## Records and publication rules

`app.case(seed)` returns `(initial, nodes, targets, names, frames)`. The first
input is an optional city bulletin. Each centre supplies its name, arrival
instructions, grant in cents and an optional reason for pausing bookings.
Twelve records follow each centre. Each gives a title, time, room, fee in
cents, seat capacity and booking count. A listing keeps the same path when
staff change its title, time or room.

The advertised fee is the class fee less the centre grant, floored at zero.
A full class offers a waiting list. During a grant review the pause message
replaces the price and seat count. Staff can reconcile earlier reservations
and revise prices during the pause. The next public offer reflects those
edits when booking resumes. Prices apply to prospective registrations.

An editorial shift for each centre mixes changes to individual listings,
paired roster updates, directions, a grant increase, a poll and a room
confirmation. Two centres pause bookings during review. Publishing and
withdrawing a city bulletin each affect all 96 notices.

## Two implementations

The graph uses 609 inputs, 400 calculations and 96 named targets. Each
centre shares its footer and pause message across twelve listings. Each
listing computes the fee, places, registration line and final text.
Recomputing the graph in full for all 95 frames takes 38,000 node calls.
Changing a room reaches just the final text node. A centre grant reaches
36 computations across twelve listings. A city bulletin reaches eight
footers and all 96 notices.

`app.direct(initial, names)` prepares a sorted mapping from names to their
original input offsets and a compact JSON encoder. Each `.apply(edits)`
updates a private input list, formats the shared text once per centre and
renders all notices in one pass. A paused centre skips price and seat
formatting. No formatted rows or output bytes survive in the instance.
Sorting once is valid because the names are fixed and distinct. The
complete answer is ASCII JSON with exactly one trailing line feed.

## Reproduce the checks

Use Python 3.10 or later with the standard library. Run
`python3 -B -bb check.py` here or invoke the script by path from elsewhere.
The checks compare every direct result with full graph traversal and a
fresh sorted JSON dump. They also check path ownership, visible changes,
prices, waitlists, pause precedence and deterministic regeneration.

| Seed | Bytes across all 95 frames | Changed notices over 94 updates | Unchanged updates |
| --- | ---: | ---: | ---: |
| 1 | 1,651,840 | 447 | 22 |
| 2 | 1,651,357 | 456 | 23 |

About 5% of the 9,024 notice positions change across the 94 updates
on either seed. During the two reviews, six
edits per seed leave the public notices unchanged. A fee increase can also
leave a subsidised class free. Even when no notice changes, the caller
still receives the entire board.

This is a synthetic publication workflow with fixed listing identities,
a single currency and one editor at a time. It omits transactions, payment
processing and delivery to subscribers. Output volume and change counts
describe the workload. They do not measure runtime.

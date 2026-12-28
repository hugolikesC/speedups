# Event equipment rental availability

A rental desk quotes interchangeable units from one pool, such as folding
tables. Two other event groups already have bookings. Each quote is an
independent snapshot. It does not reserve units for the next quote.

Each 17-integer row starts with total stock and the count unavailable for
maintenance throughout the horizon. Three five-field groups follow in order,
one proposal and two existing bookings. Each group gives units, event start,
event end, service tier and one-way travel time. Stock is nonnegative,
maintenance is between zero and stock, quantities are positive and travel
is nonnegative. All times use integer half-hour slots relative to a common
origin. Each event starts before it ends. The end is exclusive.

| Tier | Service | Slots before the event | Slots after the event |
|---|---|---:|---:|
| 0 | Counter pickup | 0 | 0 |
| 1 | Packed pickup | 1 | 1 |
| 2 | Delivery | 2 plus travel | 2 plus travel |
| 3 | Delivery with installation | 6 plus travel | 4 plus travel |

The answer gives the proposed stock hold's start and exclusive end, units
offered for that whole interval and units short. A hold may begin before
slot zero. The desk can reassign identical units between disjoint bookings.
It takes the peak simultaneous demand during the proposal, ignoring bookings
outside it. Two intersecting holds that both overlap the proposal have a
common interval with it. Their quantities add there. Otherwise the greater
overlapping quantity suffices. Existing commitments may exceed working
stock after repairs take units out of circulation. Offers never go below zero.

For example, a customer wants eight of ten working units from slot 10 to 20.
One group holds six until slot 14, when a second group takes four. With no
extra handling, four units can be offered and four are short. If the second
group starts one slot earlier, all ten are committed during that slot.

For each seed, the ordinary stream has 36 pool snapshots with four inquiries
each. The desk compares two distinct service tiers per inquiry. The adverse
stream draws a fresh pool, bookings and inquiry for every quote. Each has
288 rows and an empty request tuple. All three groups can use any tier.
The generated pools contain 12–120 units and events last 3–18 slots.

`compute` evaluates one quote. The direct batch baseline `special` unpacks
each row, expands the three windows and sets irrelevant booking quantities
to zero before computing peak demand. It uses constant work per row and
stores the answers in order. This model excludes transit routing, staff
capacity, individual serial assignments and additional bookings.

Run `python3 -B check.py` here on Python 3.10 or newer. The independent
reference checks every slot, including the boundaries of adjacent holds.

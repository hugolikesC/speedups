# Parcel backlog at shift change

A sorter diverts parcels with unresolved barcodes into a lane for destination
lookup. At handover the incoming crew needs the remaining parcel count for
each lane, in the same order as the logs. Each lane holds 32 parcels.

Every ten seconds the gate first offers up to four dispatch slots for
waiting parcels. Unused slots expire. Up to four newly scanned parcels then
request admission. Overflow goes to a separate lane outside this count.
The event byte is five times the number of dispatch slots plus the number
of arrivals. All 25 codes have several possible outcomes.

For example, code 17 offers three slots and brings two arrivals. Starting
with one parcel, the lane releases one and finishes with two. Starting with
31, it finishes with 30. Eight consecutive cycles of four arrivals and no
dispatches fill the lane from any starting count.

## Synthetic shifts

Each case contains 32 independent eight-hour logs of 2,880 events each.
Initial occupancy ranges from zero to 32. Each cycle uses four independent
trials for dispatch slots and four for arrivals. The dispatch probability
is fixed per lane. The arrival probability changes with each trailer wave
of five to twenty minutes. A local seeded random stream supplies all draws.

## Manual calculation

Consider a suffix of the log as a function of the count entering it. Each
event adds arrivals minus dispatch slots, with the result bounded below by
the new arrivals and above by capacity. Composing these functions preserves
the form of an integer shift clipped to an interval.

Starting with the identity, the implementation reads events backward. The
two endpoints of a transition row give the smallest and largest possible
outputs. Passing them through the current suffix gives the new bounds.
The change at occupancy 16 gives the shift for that event because neither
limit binds there. If the bounds meet, the final count is independent of
the earlier log.

Reverse processing uses at most one eighth of the log, a heuristic to
limit extra arithmetic on balanced traffic. If the bounds remain distinct,
a forward pass evaluates the remaining prefix and applies the clipped shift.
The calculation takes constant extra space per lane and at most linear
work. It requires the stated queue rule and does not recover parcel
identities, intermediate counts or total diversions.

Run `python3 -B check.py` here with Python 3.10 or later. It checks both
seeds against chronological evaluation, all single transitions, empty
inputs, saturation, balanced traffic, result types, order and saved replies.

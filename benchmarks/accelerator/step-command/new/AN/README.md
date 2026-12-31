# Assigning ferry passes to three loading lanes

The ticket desk keeps each booking together and assigns successive
parties to lanes in round robin order. A tick issues one party’s passes.
The manifest cycles through cars, vans, motorcycles and trailers.
Four bookings move the next assignment forward by one lane.

The first three fields give seconds of work already assigned to each
lane, starting with the next lane to receive passes. The last two count
vehicles and their combined waiting time before loading. Cars already
queued at opening contribute to both totals.

If the lane has q seconds booked, a party of k vehicles taking s seconds
each starts at q, q+s and so on. The desk adds those waiting times,
extends the lane by ks seconds and moves it to the back of the rotation.

Each tick adds at most six passes and 40 seconds of work. Lane times
grow linearly and total waiting at most quadratically. Through 10¹⁵
ticks, results and composed coefficients fit in 108 magnitude bits.
All lanes start together with fixed service times and no capacity limit.

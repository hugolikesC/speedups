# Weekly freight reservations and terminal charges

A terminal tracks pallets booked on its next three departures, cumulative pallets shipped, pallet nights in storage and total charges in cents. One tick covers one day, starting on Monday. Monday, Wednesday and Friday departures take the nearest booking plus late arrivals. The remaining reservations move forward one departure. New bookings enter all three groups after dispatch. Each pallet left overnight incurs a storage fee, with a weekend surcharge.

Every seven days contain three departures, so no opening reservation remains after a week. The same weekly intake then produces identical closing stock. The three cumulative accounts never feed back into bookings and grow at most linearly. At most 72 pallets arrive for storage daily. Even allowing seven days of intake plus opening stock, daily charges stay below four million cents.

The model assumes guaranteed space and a repeating contract. It excludes cancellations, delays and capacity limits.

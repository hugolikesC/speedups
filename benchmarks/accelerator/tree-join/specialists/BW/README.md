# Route exposure from independent timetable branches

This solver assumes the four tables, three joins and route grouping of
application G. It counts stores and sums stock pressure by part. Each
fitment adds that store count and its criticality times the pressure
sum to the vehicle family. A separate pass counts surveys and sums
crowding by service window.

For one departure every matching survey pairs with every matching
fitment and store. Counts therefore multiply. Distributing the weight
products gives the two branch sums multiplied by the bus count. A zero
sum preserves all matches. Only routes with matches enter the sorted
output.

Both key lookups precede any route update. After a missing key the
remaining departures use explicit presence checks. This avoids repeated
exceptions but adds checks even after an isolated miss. Storage grows
with distinct keys, including inventory for unused families.

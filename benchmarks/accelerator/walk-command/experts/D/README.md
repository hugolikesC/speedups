# Freight margins by route position

Each round trip occupies consecutive dispatch codes. Its last leg returns to the yard. A feeder also points backward, but the preceding code never points into it. At most fourteen feeders precede a route of at most twenty-four legs. A lone yard shunt forms a cycle of one.

Sparse requests follow feeders as needed and reuse the latest route’s prefix sums. For larger batches a forward scan records each leg’s position and each feeder’s distance, entry and accumulated cost. Requests ending inside a feeder chain walk only that short prefix.

Adding the remaining steps to the entry position gives a lap count and final position by integer division. Subtracting the entry prefix removes earlier departures. Local sums fit signed 32 bits. A full-width product check reserves room for the prefix correction and sends larger totals to arbitrary precision.

The layout bounds give linear worst-case work and storage across states and requests.

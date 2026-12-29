# Packing bench labels from dispatch records

A packing bench needs a service, destination zone, carton size and shipping band for every parcel in dispatch order. Each printable record begins with a 14-digit dispatch reference and a space. Removing those 15 characters leaves the packing profile. Different parcels can use the same profile.

For example, `P07 300x200x120 00950` means priority service to zone 7, a box measured in millimetres and a packed mass of 950 grams. The display reads `Priority zone 7 - Box 30 x 20 x 12 cm - 1.5 kg band`.

## Label rule

The synthetic service codes E, S, P and X mean economy, standard, priority and express. A two-digit zone follows the code. Three positive millimetre dimensions use three digits each. The final five digits give grams. Fields are separated by single spaces.

For this example, every 5,000 cubic millimetres counts as one gram of dimensional weight. Take the larger of dimensional and actual weight and round up to the next half kilogram, leaving exact multiples unchanged. The example box occupies 7,200,000 cubic millimetres, equivalent to 1,440 grams. Only display formatting uses decimal units. Band decisions use integer arithmetic.

## Sharing work

The batch implementation saves complete labels by profile. It also saves each route prefix and each carton's dimensions and minimum band. Rounding up preserves order, so rounding each weight separately and then taking the larger band is exact. Different weights on different routes can reuse the entire size and band suffix when their carton and final band agree. This can help even with distinct profiles throughout.

All tables start empty on each call. They hold one entry per distinct profile, route, carton and observed combination of carton and band. Short jobs or uncommon carton sizes can leave too little reuse to justify building those tables.

## Synthetic records

The dispatch reference combines a ten-digit batch number and a four-digit position. An odd stride permutes a pool of 16,384 profiles. Each slot identifies a service, zone, carton and 250-gram interval. The exact mass stays inside that interval. Thus the first 8,192 slots visited are distinct. Cycling the position modulo k before that permutation gives exactly k profiles independently of the requested batch length.

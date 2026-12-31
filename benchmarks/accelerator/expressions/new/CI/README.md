# Comparing carton placements at packing stations

A warehouse is choosing the next carton for each partial pallet. Each top layer has two rows of three positions. One or two positions remain open. Occupied positions determine both the unused share of a 120 kg layer allowance and the signed lateral mass moment. Lower layers are assumed centered.

An opening belongs to one pallet. An incoming carton fits when its mass is at most the remaining allowance. Some cartons may turn halfway around, reversing their internal offset. Each permitted orientation counts separately. Multiply carton mass by the signed distance of its mass center from the pallet centerline and add the current moment.

Each station reports a count and a sum of squared moments in kg² cm². Dividing by the count gives a mean imbalance score across alternative placements. The model ignores vertical stability, support conditions and competition for cartons.

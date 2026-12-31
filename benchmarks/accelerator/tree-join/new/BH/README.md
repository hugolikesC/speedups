# Receiving options by storage site

A regional inventory service compares possible placements for incoming cartons. Each ticket lists products from one supplier. Popular storage classes recur across products. Most lines receive one or two cartons, with a 3% chance of a correction and a 2% chance of a hold.

Each product belongs to one storage class. A site offers at most one pool per class. Each pool lists its own handling methods and compatible bays. A receipt line can reach at most four pools, each with up to three methods and five bays. This bounds the count at 60 choices per line.

Site counts include every configured placement. The weighted total multiplies signed cartons by handling units per carton and availability flags for the pool, method and bay. It sums across alternatives. Actual placement would require choosing one option and tracking capacity as stock arrives. The model assumes every listed method can serve every bay in its pool.

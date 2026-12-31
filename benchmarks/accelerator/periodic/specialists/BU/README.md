# Summing railcar exchanges across repeated rosters

The first three fields count cars at the east elevator, west elevator and port. Each dispatch swaps one elevator block with the port block. The remaining fields accumulate loaded and empty car trips, loaded and empty car-kilometres, and train-kilometres.

One scan finds the roster permutation. An odd number of swaps exchanges two positions. An even number either restores the starting vector or rotates three positions. Pairs of rosters therefore see both arrangements in the first case. In a rotation, every position sees all three blocks once per triple. This gives both the sum of all complete roster starting vectors and the actual start of the final partial roster.

Swaps and car movements are linear. Add that partial starting vector to the sum, process the shared prefix once, then subtract the partial inventory at its stopping point. The remaining slots charge only complete rosters. Empty trips equal loaded trips minus the change in port inventory. Fixed train distances scale with dispatch counts.

At most two scans of the supplied roster suffice regardless of the horizon. The proof requires whole-block exchanges and independent ledger fields.

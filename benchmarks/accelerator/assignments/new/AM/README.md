# Weekly panel production ledger

A panel plant alternates two press loads, measured in pallets. At the start of each week the previous load finishes curing and enters ready stock. The plant starts the scheduled load and exchanges the two planned quantities. It ships a fixed quota immediately. Each remaining ready pallet occupies storage for seven days.

The ledger records cumulative starts, shipments and pallet-days. Opening balances assume steady ready stock before a schedule change. The initial curing load can differ from either planned load. The ready reserve covers that difference and the smaller production week. The model assumes no losses, delays or storage limits.

Two planned loads exactly cover two shipments, so ready stock repeats every two weeks after the first dispatch. Cumulative totals grow linearly. For arbitrary starting fields the stock coefficients grow at most linearly. Summing weekly stocks bounds every coefficient after t positive weeks by 7t(t+1)/2, below 2¹⁰² through 10¹⁵ weeks. All offsets are zero.

# Relief truck loads on a delivery route

A dispatcher compares relief runs covering any nonempty consecutive group of stops on one road. Each run leaves the depot carrying an equal consignment for every assigned stop. The output sums kilogram-kilometres across the candidate runs. These are alternatives, so the total measures the whole scenario set.

The outer index selects the last stop and the inner index selects the first. Stop zero lies a fixed distance from the depot. Subsequent gaps are equal and measure an even number of kilometres. The average delivery distance therefore equals the distance to stop zero plus half the gap times the sum of the two indices.

Multiplying that average by the number of deliveries and the kilograms per consignment gives the payload distance. The model excludes empty returns, diversions and truck capacity limits.

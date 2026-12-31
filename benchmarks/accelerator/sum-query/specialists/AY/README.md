# Summing courier time one route at a time

The solver assumes the fixed parcel locker expression. A duty selects banks by route and couriers by ID. Each bank selects controllers by model. Every physical combination contributes, including repeated profiles.

Index both profile tables separately. If the number of keys equals the row count, each key has one original row. Otherwise a second pass records the count and three field sums for every key.

For each bank, multiply its delivery and collection counts by its controller count. Add these quantities and the controller count to the route. Also accumulate controller seconds from login and both item operations. Consecutive banks can share running totals. A later return to the same route restores its accumulated values.

Each duty now needs two lookups. Multiply route item quantities by the corresponding courier time sums and stops by the setup sum. Charge controller and audit seconds once per matching courier. Multiply the result by the run count.

Expected work is linear in input rows under ordinary dictionary hashing. Extra space scales with distinct profile keys and routes.

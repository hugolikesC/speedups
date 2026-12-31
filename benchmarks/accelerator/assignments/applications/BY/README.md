# Monthly carton storage charges

An archive adds one receiving bench each month. Each bench takes in 24 cartons. Last month’s staged cartons enter permanent storage on the first day of the month. New arrivals remain staged until next month. Assigning both counters together lets the storage update read the previous batch size.

The ledger records benches, staged cartons, stored cartons, cumulative carton-months and cumulative charges in cents. Receiving costs 75 cents per carton. Storage costs 8 cents per carton-month. The opening ledger includes fees for the initial staged batch, which can be a partial load.

Intake grows linearly, stored inventory quadratically and cumulative occupancy and charges cubically. Even after 10¹⁵ months, the integer balances and composed coefficients fit within 160 bits. The check compares individual months with a calculation based on how long each batch remains stored.

The model assumes unlimited space, fixed rates and no withdrawals.

# Printed guides for overlapping exhibit tours

One tour enters every slot. Three carts carry the same guide through the
entrance, gallery and exit. Each tick issues the booked copies at all three
stations. Staff check every leftover exit copy, add one sealed sleeve from
storage and wheel that cart back to the entrance. Four fresh sleeves arrive
after every fourth slot.

The state counts copies on each cart in station order, copies in storage,
total issues and total inspections. A reused guide can be inspected again.
The seed sets sleeve size, demand and opening stocks.

Each cart serves all four booking types in twelve ticks. Together they
require exactly four sleeves. Cumulative excess demand cannot exceed twelve
copies per cart, below the smallest opening buffer of fourteen. Stock levels
repeat and both counters grow at most linearly. The plan assumes reliable
deliveries, exact attendance and no damaged guides.

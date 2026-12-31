# Adding a wagon block to a scheduled freight train

A dispatcher screens whole loads between two terminals. Each service agreement specifies distance in kilometres, haulage cents per gross tonne-kilometre and a coupling fee per wagon. Each departure names its agreement and records the length limit, occupied length and remaining space in decimetres.

An available block consists of identical wagons that stay together. Length, tare and payload capacity scale with the wagon count. A block must fit the departure’s spare length. A bid must fit the block’s payload capacity in tonnes. Exact fits qualify.

For each agreement, count feasible departure, block and bid combinations. Sum the revenue in cents after handling, booking, coupling and haulage for both cargo and empty wagons. Negative margins remain visible in the sum.

These are alternative choices. The model assumes compatible equipment and excludes scheduling conflicts, traction limits and route clearance checks.

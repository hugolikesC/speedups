# Workstation rent after delayed activation

A rendering workstation is reserved for n fifteen-minute slots. Each ledger unit is one hundredth of a cent. The renter pays only for online slots. The initial quota is a seeded fraction of the reservation, rounded up. Once that many online slots have elapsed, rent per slot falls. Each completed online slot leaves one preview file in storage, billed from the following slot.

Before activation, the provider grants increasing credits for missed slots. Credits stop at a fixed cap. Their uncapped cumulative value is quadratic because each credit increases by a constant step. A second comparison checks whether the next credit would exceed the cap. Only the unused balance is granted in that slot.

The model assumes uninterrupted operation after activation and retention of all previews. Extreme durations exercise exact arithmetic. Checks sample the longest reservations using differences of cumulative charges.

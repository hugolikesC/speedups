# Following parcel delays across feeder junctions

Consecutive sensors form runs. Each terminal returns to its own start or joins an earlier run. The solver builds only requested runs and their dependencies. A circuit sensor stores the delay accumulated before it. Working backwards from each feeder junction extends that value by subtracting departure costs. The destination value minus the starting value gives the delay after adding one circuit total per wrap.

Each run records when a parcel reaches the circuit and how to convert its position to a circuit offset. Shorter trips can skip entire feeders. Each sorter has at most 343 sensors and 56 feeders, so work and space are linear in sensors plus requests.

Endpoint differences fit within 686 million. Lap products exceeding 9 × 10¹⁸ in magnitude use big integers. Generated delays are smaller. Tests also exercise the wider signed cost limits.

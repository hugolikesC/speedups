# Reshelving cart schedules

A library planner wants to know where a cart will stop next and how far ahead of schedule it will be. Each step handles the current stop and pushes the cart to the next one. Its cost is the actual time in seconds minus the planned allowance. A positive total means the cart is late.

Return desks feed a shared approach to a loading dock. Each dock serves its own floor. Carts follow shelf labels up one aisle and down the next, then return for another load. Each bay receives zero to four books. Loading time depends on the round's book count. Turns and the trip back add travel time.

Forecasts start at dispatch points or partway through a round. The model repeats a fixed workload and excludes queues, breaks and changes in demand. Large horizons represent repeated rounds under those assumptions.

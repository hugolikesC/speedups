# Forecasting maintenance appointment overruns

A facilities planner checks whether crews have enough booked time for upcoming visits. A state identifies one appointment. Its cost is the estimated service time plus the transfer to the next appointment, minus the booked allowance, all in minutes. Positive totals indicate extra time needed. Negative totals indicate spare capacity.

Each crew follows a repeating circuit of buildings, with several appointments per site and longer transfers between sites. Outstanding jobs form short lists that end at a building’s regular entry point. Subsequent rotations skip those completed jobs. Work order numbers are shuffled independently of visit order.

Forecasts usually start at a building or backlog handoff. Others resume partway through a route. Each answer gives the next appointment and the cumulative minute balance after the requested visits. Forecasts are independent. Fixed estimates exclude cancellations, changes in traffic, shift breaks and reassignment between crews.

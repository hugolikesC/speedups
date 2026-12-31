# Allowing time for coach changeovers

A depot planner compares the time between runs with the time needed to prepare a coach. Each changeover window groups interchangeable coaches and proposed departures.

The arrivals table gives window, incoming service, scheduled minute and route. Departures give window, slot, departure minute and route. Records give incoming service, observed arrival minute, frequency and batch. A service can recur in several timetable variants. Turnarounds give batch, preparation minutes, frequency and crew.

Every arrival pairs with every departure in its window. The planner combines that service's observations with all preparation batches because the fleet uses a standard procedure. Each combination contributes the squared difference between departure and readiness in minutes, weighted by both frequencies.

The total penalizes idle time and shortages equally. It assumes independent preparation times and scores alternatives without assigning vehicles or checking simultaneous crew availability.

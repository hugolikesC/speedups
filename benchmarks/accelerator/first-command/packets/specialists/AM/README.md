# Four checks for a scenic railway timetable

Sorting feeder parties by platform arrival lets a sweep admit each once as departure times increase. At each departure, multiply the passenger count by the departure time, subtract passenger-weighted arrival times and apply train frequency.

For n uphill legs, the gaps first, view − first, last − view − 1 and n − 1 − last sum to n − 2. The four nonnegative gaps give (n + 1)n(n − 1)/6 choices. Symmetry gives mean span n/2 and mean viewpoint (n − 2)/2. One leg gives zero choices.

Dispatch skips repeating headways and rebuilds only surviving ready times. Their sum increases by each slack increment plus one fixed circuit duration. Subtraction recovers cumulative slack because conflicts never delay departures.

After at most one siding move, consecutive station numbers allow whole laps and two prefix lookups per walk. Building these sums costs one pass per route.

The solver assumes these fixed formulas, ignores source text and retains no cache.

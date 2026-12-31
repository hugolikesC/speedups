# Checking a scenic railway timetable

Each draft pairs an uphill excursion with a return service and feeder buses. Four checks share the route and departure plan. Their order varies between drafts.

The connection check sums waiting passenger-minutes across feasible transfers, weighted by weekly train frequency. A bus party must reach the platform by departure. The excursion check totals journey minutes over every choice of origin, intermediate photo stop and destination uphill. Higher viewpoints receive longer breaks.

The dispatch check rotates trainsets through a repeating departure pattern. It reports the next departure minute, each trainset’s ready time in turn order and total scheduled slack. A negative margin records a conflict without delaying later departures. The route check follows station departures or siding entries and returns the next location and elapsed minutes.

These synthetic alternatives assume fixed running times. Transfer totals compare possible pairings and do not assign actual passengers.

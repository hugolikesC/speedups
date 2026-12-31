# Loading bay use across delivery waves

A depot repeats eight quarter-hour loading slots. Vans occupy a bay for one slot, box trucks for two and trailers for three. The integer seed selects a route mix and the number of staffed bays. Opening reservations include vehicles from the previous cycle.

The first two fields count vehicles needing one or two more slots. The remaining fields accumulate dispatched vehicles, occupied bay-minutes and idle bay-minutes. Dividing occupied minutes by total bay-minutes gives utilization over any nonempty interval starting at opening.

Each tick counts existing vehicles and new starts against capacity. Vans and vehicles with one slot left depart. New trucks and vehicles with two slots left move into the one-slot group. New trailers replace the two-slot group.

At most ten vehicles need bays simultaneously. Opening reservations clear within two ticks and totals grow at most linearly. The plan assumes punctual arrivals, fixed loading times and interchangeable bays.

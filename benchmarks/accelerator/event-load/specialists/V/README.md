# Hourly crane hire after early returns

A hire adds its rate at pickup and subtracts it at the booked end. An early return immediately follows its hire and credits the last few hours. Its positive change at the booked end cancels the previous negative change there. Moving that negative change to the actual return saves two endpoints. The solver checks the match and keeps both ordinary endpoints for unmatched credits.

Crowded calendars have many simultaneous shift changes. When the horizon is at most twice the entry count, a dictionary combines changes by hour before sorting. Otherwise the solver sorts the shortened endpoint list.

The sweep credits each elapsed span to the preceding rate. Simultaneous changes consume no time. Leading and trailing gaps count at zero.

With expected constant-time dictionary operations, n entries cost O(n log(n+1)) time and O(n+1) space. The crossover is a heuristic. Empty hours require no individual storage.

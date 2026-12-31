# Climbing against a hiking plan

A hiker plans to climb 40 vertical metres per kilometre. Each step follows a marked 250 metre leg. The ledger adds the uphill portions before and after the midpoint, then subtracts the planned 10 metres. Descents never erase climbing already done. A query returns the final directional marker and the number of metres above or below plan.

The synthetic network contains separate hill circuits of different lengths. Access paths from trailheads can merge before reaching a circuit. On reversible routes each marker has two states sharing the same terrain. Walking a full circuit in either direction gives equal ascent, though shorter walks can differ. Requests include paired comparisons, trailhead departures and starts partway along a route.

The model assumes fixed directions and repeated laps. It ignores elevation changes between samples, travel time, weather and fatigue.

# Returning a cleaning robot to its patrol

Each spill job contains at most ten instructions. One more instruction at a shared gate returns the robot to the aisle patrol. Regular patrols never lead back to spills. Eleven steps therefore put every start on a cycle.

Shorter requests run directly. For longer requests, probe up to eleven steps for a known waypoint. On a miss, trace one complete patrol from the probe endpoint. Store each waypoint’s position and the signed cost accumulated before reaching it. Extend these coordinates backwards along the approach, subtracting one step and its cost each time.

Adding the requested steps to the starting position gives a nonnegative patrol coordinate. Divide it by the period. Whole turns plus the final prefix, less the starting cost coordinate, give the exact schedule deviation in milliseconds.

Work is linear in states and queries. A short request can still trigger indexing an entire patrol. Longer approaches would invalidate the shortcut.

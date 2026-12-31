# Trail counter readings by weather group

A park takes repeated readings from counters around a loop. Each observation records signed flow, counter ID, sampling period and prevailing weather. Rain and fog shift the flow distribution toward zero. Weather tends to persist across periods.

Join each counter to its marked approach routes, each approach to adjoining spurs and each spur to survey markers. Independently join the sampling period to local weather reports. Group by the prevailing weather in the observation.

Each matching combination counts once. Multiply the flow by route orientation, turn availability, marker priority and agreement between local and prevailing weather. Closed turns and conflicting reports contribute zero weight while retaining their counts. The total scores possible survey locations. Several combinations may describe the same walkers.

Every observation has one to three routes, one to four turns per route, one to three markers per spur and one to three reports. This bounds the count at 108 combinations per observation.

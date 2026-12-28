# Closing inventory at bicycle rental stations

A station has 24 docks. Each history gives its opening bike count and a chronological stream of requests. The report returns one closing count per station, in input order. A pickup can take only the bikes present. A return can use only empty docks. Group and van requests accept partial quantities. Unfulfilled units leave the station's records without creating a queue.

| Event code | Request |
| --- | --- |
| 0 | Rent one bike |
| 1 | Return one bike |
| 2 | Rent up to two bikes |
| 3 | Return up to two bikes |
| 4 | Load up to four bikes onto a van |
| 5 | Unload up to four bikes from a van |

For example, start with three bikes and apply codes 2, 0, 0, 3, 5. The successive counts are 1, 0, 0, 2, 6. No single event resets the station. Six successive van unloads can fill it from any opening count.

## Workload

Each seed generates 48 independent histories covering two weeks. Each day has morning, midday, afternoon and evening traffic. Residential and business locations have opposite commuter flows, and mixed locations have balanced demand. Weekends have more paired requests. Occasional van visits follow weekday commuter peaks. These are synthetic local requests. The model does not track customers, travel between stations or van inventory.

## Manual calculation

For capacity C, each table row adds a signed change and clips the result to the interval from 0 to C. The two endpoint entries sum to C plus that change. The implementation recovers all six changes from the supplied table on each call.

Scan a history backward. A processed suffix maps incoming count x to x + s clipped between L and U. Begin with s = 0, L = 0 and U = C. Prepending a change d gives a new shift t = s + d. Clipping the earlier event and then adding s would first restrict x + t to the interval from s to s + C. This interval contains L through U, so clipping directly to those narrower bounds gives the same answer.

If t is at least U, every possible incoming count gives U. If t + C is at most L, every count gives L. Otherwise set L to the greater of L and t, U to the lesser of U and t + C, and s to t. The code keeps these bounds as the greatest suffix sum and C plus the least suffix sum, including the empty suffix. If the bounds never meet, apply the final shift and bounds to the opening count.

This needs only a few integers per history and may inspect every event. Alternating rentals and returns can preserve the effect of the opening count indefinitely. The method requires clipped additive changes and access to the complete history. All-or-nothing group reservations would need different transitions.

Run `python3 -B check.py` with Python 3.10 or later for comparison against direct table replay.

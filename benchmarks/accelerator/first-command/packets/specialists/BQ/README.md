# Four boat hire reports in one batch

The solver handles each depot report in input order. Model codes are consecutive and tariffs are listed in code order, so subtracting the first code locates an order's unique tariff.

For offers, the gaps before launch, up to the lesson end, up to the hire end and after return sum to n minus one. The four gaps are symmetric across all n(n+1)(n+2)/6 choices. Adding one inclusive hour gives mean hire and coaching lengths of (n+1)/2 and (n+3)/4. Delaying division keeps prices exact in cents.

Fixed hire durations leave only the newest departures on hire, followed by any surviving initial batches. Subtracting those boats from the fleet gives ready stock.

Ramp links descend to consecutive circuit docks. A prefix sum gives minutes for any remaining distance, including complete laps. Unordered tariffs, different shift rules or arbitrary dock numbering would require different algorithms.

# How long are rental skates out on the ice?

The rink tracks the number of pairs away from the rental desk. A ticket adds its party size from pickup until return. If some skaters leave early, a negative entry covers the rest of their ticket. At least one pair remains out until the ticket closes.

Each ten-hour day has six ninety-minute sessions. Afternoon sessions attract more tickets. Most parties take one to five pairs, while weekday mornings also bring school groups. Most returns coincide with the bell. Late returns can overlap the next pickup queue.

The model adds one opening day per 360 ledger entries, rounding up. It omits nights and rounds minute timestamps to the nearest tick across the requested horizon. Short rentals may collapse to zero ticks. Each requested entry counts an issue or adjustment. Stock limits and queues are unmodeled. The dense control scans one change array and needs memory proportional to the horizon.

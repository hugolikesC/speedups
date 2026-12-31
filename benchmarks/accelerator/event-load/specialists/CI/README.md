# Counting minutes of park reservations

The booking calendar starts each day at six in the morning. Even the latest league session ends within that day. The solver groups sparse bookings by day, prices isolated permits directly and splits two lines sharing an end at the later start. Other groups use a local sweep of signed endpoint changes. Subtracting occupied minutes from the horizon accounts for empty days, gaps and full cancellations.

For horizons up to 90 minutes per input line, the solver allocates at most six quarter-hour slots per line plus a sentinel. Starts and lengths align to these slots. Rounding a clipped end upward extends only the final load, so the solver deducts the padding from that load. A final day of at most fifteen minutes allows individual minute starts and gets its own short scan.

These shortcuts depend on the calendar rules. The density cutoff is a heuristic.

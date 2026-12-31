# Timing a conveyor inspection puck

An inspection puck passes numbered belt markers. A replay predicts the final marker after a given number of crossings and reports how early or late the puck arrives. Each section has a one-second allowance. Its starting marker stores the travel time in milliseconds minus 1,000. Positive totals mean late arrival.

The synthetic fleet contains independent circuits. Two launch arms merge onto a feeder that delivers the puck to a recirculating belt. Transfers add time, as does a camera on each lap. Tiny layouts use a single loop. Replays start at launches, cameras or arbitrary markers. The first runs for the full horizon. Other lengths range from half the horizon, rounded down, to the full horizon.

Section times stay fixed across visits. Replays represent separate trials, so the model excludes queues, changing speeds and interference between pucks.

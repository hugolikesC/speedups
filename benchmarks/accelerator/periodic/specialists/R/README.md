# Counting camera exposures without replaying seconds

The conveyor camera takes one frame after a busy interval of two to four seconds and another after a longer quiet interval of at most six seconds. The six counters track frames, pending events, pending event-seconds, events in the latest frame, total tagged events and their cumulative delay.

Each event arrives at the beginning of a second. At an interval’s end, arrivals in the last second have waited one second, those in the preceding second two, and so on. A weighted sum gives their exact delay. The same rule applies to any unfinished prefix.

Every shutter clears both pending counters. The first capture alone inherits the original pending events, their existing delay and one extra second per event for every second until that capture. Before it, the previous frame stays unchanged. All subsequent complete periods contribute identical totals, even with signed counters.

The specialist multiplies the period totals by the repetition count and handles the remainder separately. At most three window calculations and constant auxiliary space suffice. Run `python3 -IBS -bb check.py path/to/workload.py` against the camera workload.

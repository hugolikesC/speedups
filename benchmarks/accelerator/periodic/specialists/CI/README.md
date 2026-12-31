# Counting the closing balances affected by each shift

A repair workshop repeats five workdays. Its state records doors waiting for bonding, curing overnight, ready for finishing and completed, then cumulative door-days in the two queues. The specialist reads each day’s net intake, bonded batch and finishing quota directly from the schedule.

For a positive horizon, use Friday’s bonded batch as the regular supply on Monday. Add the actual starting curing count minus that Friday batch to the opening finishing queue. This corrects the first Monday and every later closing balance. The last shift supplies the final curing count.

The number of complete weeks and extra days gives each weekday’s occurrence count. Multiply each queue change by that count for its final balance. For cumulative waiting, a change on the first day affects every closing. The next Monday affects five fewer. Sum this arithmetic progression. Moving events one weekday later removes one closing per occurrence, including the event that falls outside the horizon.

The fixed schedule needs constant storage and a fixed number of integer operations. Larger horizons increase operand sizes.

"""Budget release report processing time in nanoseconds on a production line.

The customer sets a first due turn and spaces quality checks evenly after
that. The line schedules one extra check over the same planning period.
After each turn when the line has caught up, the release report scans all
check records accumulated so far. Each report incurs a fixed setup cost.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # A short trial follows the opening turns of an eight-turn plan.
    period = max(n, 8)
    quota = period // rng.randint(5, 8)
    first_due = rng.randint(1, 2)
    setup_ns = rng.randint(8, 30) * 1000
    record_ns = rng.randint(20, 90)
    return n, period, quota, first_due, setup_ns, record_ns


def total(turns, period, quota, first_due, setup_ns, record_ns):
    effort = 0
    for turn in range(turns):
        if (
            ((quota + 1) * (turn + 1)) // period
            >= (quota * (turn + 1 - first_due) + period) // period
        ):
            effort += setup_ns + record_ns * (((quota + 1) * (turn + 1)) // period)
    return effort


def check(turns, period, quota, first_due, setup_ns, record_ns):
    # Group turns by the number of records the line has completed.
    # Stop when a new record arrives or the customer requires one more.
    planned = quota + 1
    effort = 0
    for records in range(planned + 1):
        start = max(1, (records * period + planned - 1) // planned)
        next_check = ((records + 1) * period + planned - 1) // planned
        next_due = first_due + (records * period + quota - 1) // quota
        stop = min(turns + 1, next_check, next_due)
        if stop > start:
            effort += (stop - start) * (setup_ns + records * record_ns)
    return effort

"""Closed sums of workday changes and their contributions to queue totals."""


def advance(state, schedule, ticks):
    if not ticks:
        return state

    waiting, curing, ready, completed, waiting_days, ready_days = state
    mon, tue, wed, thu, fri = schedule
    weeks, tail = divmod(ticks, 5)

    # Occurrences of each weekday in the requested interval.
    n0 = weeks + (tail > 0)
    n1 = weeks + (tail > 1)
    n2 = weeks + (tail > 2)
    n3 = weeks + (tail > 3)
    n4 = weeks

    # Monday changes persist for ticks, ticks - 5, ... closing balances.
    # Shifting each event one day later removes one closing per occurrence.
    w0 = n0 * (2 * ticks - 5 * (n0 - 1)) // 2
    w1 = w0 - n0
    w2 = w1 - n1
    w3 = w2 - n2
    w4 = w3 - n3

    a0, a1, a2, a3, a4 = mon[0][-1], tue[0][-1], wed[0][-1], thu[0][-1], fri[0][-1]
    f0, f1, f2, f3, f4 = mon[3][-1], tue[3][-1], wed[3][-1], thu[3][-1], fri[3][-1]

    # Use a cyclic supply sequence. Correct the first Monday's supply once
    # by shifting the opening queue, including for a partial first week.
    friday = fri[1][-1]
    ready += curing - friday
    b0 = friday - f0
    b1 = mon[1][-1] - f1
    b2 = tue[1][-1] - f2
    b3 = wed[1][-1] - f3
    b4 = thu[1][-1] - f4

    return (
        waiting + n0 * a0 + n1 * a1 + n2 * a2 + n3 * a3 + n4 * a4,
        schedule[tail - 1][1][-1],
        ready + n0 * b0 + n1 * b1 + n2 * b2 + n3 * b3 + n4 * b4,
        completed + n0 * f0 + n1 * f1 + n2 * f2 + n3 * f3 + n4 * f4,
        waiting_days + ticks * waiting + w0 * a0 + w1 * a1 + w2 * a2 + w3 * a3 + w4 * a4,
        ready_days + ticks * ready + w0 * b0 + w1 * b1 + w2 * b2 + w3 * b3 + w4 * b4,
    )

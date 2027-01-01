"""Membership counts and filtered sums on two event schedules.

Summing membership booleans agrees with counting one per match. An extra
filter can remove a single match or an entire shift. Python tests filters
in order, so a disjoint schedule can protect a later remainder by zero.
Reversing those filters must raise even on disjoint schedules. The term
also matters, since summing times or floating weights changes the answer.
"""


def membership(stop, last):
    arrivals = range(0, stop, 2)
    rounds = range(last, -1, -3)
    return sum(t in rounds for t in arrivals)


def filtered(stop, last):
    arrivals = range(0, stop, 2)
    rounds = range(last, -1, -3)
    return sum(1 for t in arrivals if t in rounds)


def late_shift(stop, last, opening):
    arrivals = range(0, stop, 2)
    rounds = range(last, -1, -3)
    return sum(t in rounds for t in arrivals if t >= opening)


def cancelled(stop, last, skip):
    arrivals = range(0, stop, 2)
    rounds = range(last, -1, -3)
    return sum(1 for t in arrivals if t in rounds if t != skip)


def chained(stop, last, opening):
    arrivals = range(0, stop, 2)
    rounds = range(last, -1, -3)
    return sum(1 for t in arrivals if opening <= t in rounds)


def aligned(stop, last):
    arrivals = range(0, stop, 2)
    rounds = range(last, -1, -3)
    return sum(1 for t in arrivals if t in rounds and t % 4 == 0)


def membership_first(stop, offset, period):
    arrivals = range(0, stop, 2)
    rounds = range(offset, stop, 2)
    return sum(1 for t in arrivals if t in rounds if t % period)


def remainder_first(stop, offset, period):
    arrivals = range(0, stop, 2)
    rounds = range(offset, stop, 2)
    return sum(1 for t in arrivals if t % period if t in rounds)


def times(stop, last):
    arrivals = range(0, stop, 2)
    rounds = range(last, -1, -3)
    return sum(t for t in arrivals if t in rounds)


def hours(stop, last):
    arrivals = range(0, stop, 2)
    rounds = range(last, -1, -3)
    return sum(1.0 for t in arrivals if t in rounds)


def reserved(stop, last):
    arrivals = range(0, stop, 2)
    rounds = range(last, -1, -3)
    count = 2
    for t in arrivals:
        if t in rounds:
            count += 1
    return count


def balance(stop, last):
    arrivals = range(0, stop, 2)
    rounds = range(last, -1, -3)
    count = 2
    for t in arrivals:
        if t in rounds:
            count += 1
        else:
            count -= 1
    return count


def cases():
    return (
        (membership, (1800, 1797), {}),
        (filtered, (1800, 1797), {}),
        (membership, (11, 10), {}),
        (filtered, (0, -1), {}),
        (late_shift, (1800, 1797), {"opening": 900}),
        (cancelled, (1800, 1797), {"skip": 1794}),
        (cancelled, (11, 10, 8), {}),
        (chained, (1800, 1797, 1794), {}),
        (aligned, (1800, 1797), {}),
        (membership_first, (1800, 1, 0), {}),
        (membership_first, (1800, 0, 0), {}),
        (remainder_first, (1800, 1, 0), {}),
        (times, (1800, 1797), {}),
        (hours, (1800, 1797), {}),
        (reserved, (1800, 1797), {}),
        (balance, (1800, 1797), {}),
    )

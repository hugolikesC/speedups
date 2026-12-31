"""Concurrent staff surplus or shortfall at a parcel depot."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    if not n:
        return horizon, ()

    state = (seed * 104729 + 73) % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return (state - 1) * limit // 2147483646

    # One operating day contains at most three shifts of twelve records.
    days = (n + 35) // 36
    normal, extra = divmod(n, days)
    minutes = days * 1440
    events = []

    def book(start, stop, people):
        a = (start*horizon + minutes//2) // minutes
        b = (stop*horizon + minutes//2) // minutes
        events.append((a, b, people))

    for day in range(days):
        count = normal + int(day < extra)
        if count < 8:
            starts = (480,)
        elif count < 12:
            starts = (300, 750)
        else:
            starts = (270, 570, 840)
        share, remainder = divmod(count, len(starts))
        weekend = int(day % 7 >= 5)
        for shift, opening in enumerate(starts):
            records = share + int(shift < remainder)
            start = day*1440 + opening + 15*(draw(3)-1)
            crew = 6 + draw(5) - weekend
            book(start, start+480, crew)
            remaining = records - 1

            # Two halves of a team take consecutive meal breaks.
            if records >= 5:
                lunch = start + 180 + 15*draw(5)
                early = crew // 2
                book(lunch, lunch+30, -early)
                book(lunch+30, lunch+60, early-crew)
                remaining -= 2

            # Each wave can reserve unloading, sorting and van staging.
            # The final consignment can need only the first one or two.
            for offset in (15, 165, 315):
                if not remaining:
                    break
                arrival = start + offset + draw(21)
                cages = 9 + draw(16) - 3*weekend
                belt = arrival + 10
                finish = belt + 25 + 2*cages
                tasks = (
                    (arrival, arrival+15+cages, 1 + cages//6),
                    (belt, finish, 2 + cages//4),
                    (finish-10, finish+15+cages//2, 1 + cages//5),
                )
                for begin, end, required in tasks[:remaining]:
                    book(begin, end, -required)
                    remaining -= 1
    return horizon, tuple(events)


def direct(horizon, events):
    differences = [0] * (horizon + 1)
    for a, b, workers in events:
        differences[a] += workers
        differences[b] -= workers
    differences.pop()
    totals = Counter(accumulate(differences))
    return tuple(sorted(totals.items()))

"""Passenger-minutes in a commuter waiting room while anyone has to stand.

Minute x counts forward from the start of a boarding hold. Nobody leaves
during the hold. Staff reopen cleaned seats at the arrival rate, half an
arrival interval behind. Each crowded minute counts everyone present at
its start. The rate is per hour, so initial counters use sixtieths of a
passenger or seat. Only whole arrivals and ready seats count.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    rate = 60 * rng.randint(2, 8) + rng.randint(24, 36)
    arrivals = 60 * rng.randint(10, 60) + rng.randrange(60)
    seats = arrivals - 30
    source = (
        "sum(((rate*x + arrivals)//60) for x in range(n) "
        "if ((rate*x + arrivals)//60) > ((rate*x + seats)//60))"
    )
    return source, {"n": n, "rate": rate, "arrivals": arrivals, "seats": seats}


def direct(params):
    waiting, entry = divmod(params["arrivals"], 60)
    ready, cleaning = divmod(params["seats"], 60)
    rate = params["rate"]
    passenger_minutes = 0
    for _ in range(params["n"]):
        if waiting > ready:
            passenger_minutes += waiting
        arrivals, entry = divmod(entry + rate, 60)
        seats, cleaning = divmod(cleaning + rate, 60)
        waiting += arrivals
        ready += seats
    return passenger_minutes

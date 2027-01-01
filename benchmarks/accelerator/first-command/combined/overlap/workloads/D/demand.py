"""Planning requests from desks at a ferry terminal.

Each block of six identifiers represents a sailing forecast. In order the
reports cover passenger waits, ride minutes, boarding, feeder connections,
overflow parking and baggage. Desks request pairs of reports. The gate and
baggage crews both need the current boarding figures. The next sailing's
forecast stays in use when it moves to the gate, so inquiries can repeat
earlier work even after other sailing reports arrive.

Late calls revisit one figure or reopen a pair. The volume of calls varies
by shift. This is a synthetic model with no measured field distribution.
"""

from random import Random


def demand(seed, count):
    rng = Random(seed)
    forecasts = list(range(0, 126, 6))
    rng.shuffle(forecasts)
    current = forecasts.pop()
    call_limit = rng.randint(1, 7)
    requests = []

    # Each changeover produces at least ten requests. A packet of 128
    # therefore needs at most fourteen of the 21 available forecasts.
    while len(requests) < count:
        upcoming = forecasts.pop()
        # Passenger information checks either a feeder or a parking delay.
        reports = [
            (current, current + 2),
            (current + 2, current + 5),
            (current, current + rng.choice((3, 4))),
            (upcoming + 1, upcoming + 3),
            (upcoming + 4, upcoming),
        ]
        rng.shuffle(reports)
        for pair in reports:
            requests.extend(pair)

        for _ in range(rng.randint(0, call_limit)):
            pair = rng.choice(reports)
            if rng.randrange(3):
                requests.append(rng.choice(pair))
            else:
                requests.extend(pair)
        current = upcoming
    return tuple(requests[:count])

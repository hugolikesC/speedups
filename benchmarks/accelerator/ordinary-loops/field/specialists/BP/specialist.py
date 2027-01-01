"""Count rail changes without storing the route.

Returning to the same stop repeats every future leg, including the
crossover that closes the circuit. If a walk of m legs on m stops never
returns to its start, it has still entered a circuit. A second search
from there must close within m legs. Short trips need only a direct walk.
"""


def total(n, initial, next_stop, rail):
    if n <= 0:
        return 0

    stop = initial
    track = rail[stop]
    changes = 0
    size = len(next_stop)

    while size and n > size:
        origin = stop
        crossings = 0
        for length in range(1, size + 1):
            stop = next_stop[stop]
            arrival = rail[stop]
            if arrival != track:
                crossings += 1
                track = arrival
            if stop == origin:
                laps, n = divmod(n, length)
                changes += laps * crossings
                break
        else:
            # Even a route with a one-way approach is now on its circuit.
            changes += crossings
            n -= size

    for _ in range(n):
        stop = next_stop[stop]
        arrival = rail[stop]
        if arrival != track:
            changes += 1
            track = arrival
    return changes

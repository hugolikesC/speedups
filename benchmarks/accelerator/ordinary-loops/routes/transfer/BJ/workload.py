"""How many more metres has a sewer crawler driven with the flow than against it?

Each junction records the signed length of the pipe taken on departure. The
crawler can start on a feeder or on an inspection circuit. It follows the main
downstream and returns upstream through a parallel relief sewer. Districts
vary in feeder lengths, connection points, circuit size and pipe lengths.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    onward = []
    metres = []
    for district in range(rng.randint(2, 6)):
        head = len(onward)
        main = rng.randint(4, 28)
        relief = rng.randint(3, 25)
        onward.extend(range(head + 1, head + main + relief))
        onward.append(head)
        metres.extend(rng.randint(25, 95) for _ in range(main))
        metres.extend(-rng.randint(25, 95) for _ in range(relief))

        for feeder in range(rng.randint(2, 5)):
            inlet = len(onward)
            sections = rng.randint(1, 50)
            onward.extend(range(inlet + 1, inlet + sections))
            onward.append(head + rng.randrange(main))
            metres.extend(rng.randint(12, 65) for _ in range(sections))

    return n, rng.randrange(len(onward)), onward, metres


def total(n, start, onward, metres):
    distance = 0
    junction = start
    for i in range(n):
        distance += metres[junction]
        junction = onward[junction]
    return distance


def check(n, start, onward, metres):
    """Separate the feeder from whole circuits and a partial final circuit."""
    positions = {}
    route = []
    junction = start
    while junction not in positions:
        positions[junction] = len(route)
        route.append(metres[junction])
        junction = onward[junction]
    entry = positions[junction]
    if n <= entry:
        return sum(route[:n])
    circuit = route[entry:]
    laps, remainder = divmod(n - entry, len(circuit))
    return sum(route[:entry]) + laps * sum(circuit) + sum(circuit[:remainder])

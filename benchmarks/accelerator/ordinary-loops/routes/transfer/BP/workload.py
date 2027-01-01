"""What remains of a 100-credit festival balance after n more stops?

Each exhibition hall has introductory trails feeding a circuit of paid
demonstrations and a sponsor desk that awards credits. The current stop
is already settled. Each subsequent arrival counts, including repeat
visits. A negative balance is due on exit. The layout, fees, awards and
starting stop vary by event.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    links = []
    fees = []
    for _ in range(rng.randint(2, 5)):
        first = len(links)
        for _ in range(rng.randint(2, 10)):
            links.append(len(links) + 1)
            fees.append(rng.randint(1, 6))
        links.append(first)
        fees.append(-rng.randint(8, 28))

        # Build each trail backwards from a junction in this hall.
        # A new trail may join another trail before reaching the circuit.
        for _ in range(rng.randint(2, 6)):
            junction = rng.randrange(first, len(links))
            for _ in range(rng.randint(1, 5)):
                links.append(junction)
                fees.append(rng.randint(0, 3))
                junction = len(links) - 1

    return n, rng.randrange(len(links)), fees, links


def total(n, initial, fees, links):
    balance = 100
    stop = initial
    for i in range(n):
        stop = links[stop]
        balance -= fees[stop]
    return balance


def check(n, initial, fees, links):
    # For each starting point, combine two equal stretches of the tour
    # into a stretch twice as long. Use the stretches selected by n.
    destinations = links
    charges = [fees[dest] for dest in destinations]
    stop = initial
    owed = 0
    while n:
        if n % 2:
            owed += charges[stop]
            stop = destinations[stop]
        n //= 2
        if n:
            charges = [
                cost + charges[dest] for cost, dest in zip(charges, destinations)
            ]
            destinations = [destinations[dest] for dest in destinations]
    return 100 - owed

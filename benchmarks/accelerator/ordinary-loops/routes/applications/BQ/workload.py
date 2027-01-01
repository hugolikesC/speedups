"""Net credits in cents after n stops returning rented lighting stands.

A shuttle visits temporary event sites once, then repeats a circuit of
regular collection points and a depot. Each collection scan credits the
deposit for a batch of stands. The depot charges for unloading. Regular
sites supply the same batch size each lap. Routes, deposits, fees and the
stop where accounting begins vary between plans.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    routes = [(rng.randrange(13), rng.randint(1, 12)) for _ in range(rng.randint(2, 6))]
    count = sum(temporary + regular + 1 for temporary, regular in routes)
    # Stop numbers come from the site directory, independent of visit order.
    directory = list(range(count))
    rng.shuffle(directory)
    links = [0] * count
    credits = [0] * count
    offset = 0
    for temporary, regular in routes:
        end = offset + temporary + regular + 1
        route = directory[offset:end]
        deposit = rng.choice((200, 250, 300, 400))
        for stop, following in zip(route, route[1:]):
            links[stop] = following
            credits[stop] = deposit * rng.randint(1, 5)
        depot = route[-1]
        links[depot] = route[temporary]
        credits[depot] = -100 * rng.randint(15, 55)
        offset = end
    return n, rng.randrange(count), links, credits


def total(n, initial, links, credits):
    balance = 0
    stop = initial
    for i in range(n):
        balance += credits[stop]
        stop = links[stop]
    return balance


def check(n, initial, links, credits):
    # Split at the first revisited stop, then sum complete circuits in bulk.
    first_visit = {}
    amounts = []
    stop = initial
    while stop not in first_visit and len(amounts) < n:
        first_visit[stop] = len(amounts)
        amounts.append(credits[stop])
        stop = links[stop]
    if len(amounts) == n:
        return sum(amounts)
    cut = first_visit[stop]
    circuit = amounts[cut:]
    laps, tail = divmod(n - cut, len(circuit))
    return sum(amounts[:cut]) + laps * sum(circuit) + sum(circuit[:tail])

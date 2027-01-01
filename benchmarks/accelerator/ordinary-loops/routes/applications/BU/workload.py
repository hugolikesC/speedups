"""How far behind schedule is an exhibit tour after n audio segments?

Each layout assigns new stop numbers and routes to the galleries. A visitor
can join at any stop. After the introductory stops, a gallery repeats a
circuit or stays at a single installation that replays its soundtrack.
Each play contributes its duration minus a 90-second slot. The result is
seconds behind schedule, with negative totals indicating time saved.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    galleries = rng.randint(3, 9)
    solo = rng.randint(1, galleries // 2)
    sizes = [rng.randint(5, 24) for _ in range(galleries)]
    stops = list(range(sum(sizes)))
    rng.shuffle(stops)
    links = [0] * len(stops)
    changes = [rng.randint(45, 135) - 90 for _ in stops]

    begin = 0
    for room, size in enumerate(sizes):
        route = stops[begin:begin + size]
        for here, following in zip(route, route[1:]):
            links[here] = following
        # A one-stop circuit makes the last stop its own successor.
        repeat = 1 if room < solo else rng.randint(2, size)
        links[route[-1]] = route[-repeat]
        begin += size
    return n, rng.choice(stops), links, changes


def total(n, start, links, changes):
    result = 0
    stop = start
    for i in range(n):
        result += changes[stop]
        stop = links[stop]
    return result


def check(n, start, links, changes):
    # Record each distinct stop once, then count complete replays.
    seen = {}
    plays = []
    stop = start
    while stop not in seen:
        seen[stop] = len(plays)
        plays.append(changes[stop])
        stop = links[stop]
    split = seen[stop]
    if n <= split:
        return sum(plays[:n])
    circuit = plays[split:]
    rounds, tail = divmod(n - split, len(circuit))
    return sum(plays[:split]) + rounds * sum(circuit) + sum(circuit[:tail])

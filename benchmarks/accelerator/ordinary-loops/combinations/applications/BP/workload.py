"""How many seconds of video does a shoreline survey record over n legs?

A survey boat follows an optional approach and then circles a lagoon.
Markers identify sand, mud, rock or reeds. A change of shore type between
markers triggers one fixed-length clip, including on the return to the
first marker of the circuit. The starting marker alone records nothing.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    approach = rng.choice((0, rng.randint(1, 18)))
    circuit = rng.randint(6, 72)
    count = approach + circuit
    route = list(range(count))
    rng.shuffle(route)
    links = [0] * count
    kinds = [0] * count

    # Neighboring markers often lie along the same stretch of shore.
    kinds[route[0]] = rng.randrange(4)
    for source, destination in zip(route, route[1:]):
        links[source] = destination
        kind = kinds[source]
        if rng.randrange(4) == 0:
            kind = (kind + rng.randint(1, 3)) % 4
        kinds[destination] = kind
    links[route[-1]] = route[approach]
    seconds = rng.choice((10, 15, 20, 30))
    return n, route[0], links, kinds, seconds


def total(n, start, links, kinds, seconds):
    recorded = 0
    state = start
    for step in range(n):
        destination = links[state]
        if kinds[destination] != kinds[state]:
            recorded += seconds
        state = destination
    return recorded


def check(n, start, links, kinds, seconds):
    """Count departures by marker and subtract those along unchanged shore."""
    departures = [0] * len(links)
    marker = start
    for _ in range(n):
        departures[marker] += 1
        marker = links[marker]
    unchanged = sum(departures[i] for i, j in enumerate(links) if kinds[i] == kinds[j])
    return (n - unchanged) * seconds

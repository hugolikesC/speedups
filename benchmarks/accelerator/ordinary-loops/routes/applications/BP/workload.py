"""What net charge would a test parcel incur over n chute transfers?

A sorting hub tests its billing rules by recirculating a marked parcel.
Each arrival posts a handling fee in cents, except at a return chute
where the hub credits the sender for another sorting pass. The initial
placement is free. Seeds vary lane layouts, entry points and tariffs.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    lanes = []
    for _ in range(rng.randint(1, 5)):
        feeder = rng.choice((0, 1, rng.randint(2, 64)))
        circuit = rng.choice((2, rng.randint(3, 24), rng.randint(25, 256)))
        lanes.append((feeder, circuit))

    size = sum(feeder + circuit for feeder, circuit in lanes)
    chutes = list(range(size))
    rng.shuffle(chutes)
    links = [0] * size
    fees = [rng.randint(1, 8) for _ in chutes]
    entries = []
    offset = 0
    for feeder, circuit in lanes:
        lane = chutes[offset:offset + feeder + circuit]
        entries.append(lane[0])
        for src, dest in zip(lane, lane[1:]):
            links[src] = dest
        # The return belt bypasses the feeder on subsequent passes.
        links[lane[-1]] = lane[feeder]
        fees[lane[-1]] = -rng.randint(2, 10)
        offset += len(lane)
    return n, rng.choice(entries), links, fees


def total(n, initial, links, fees):
    result = 0
    chute = initial
    for i in range(n):
        chute = links[chute]
        result += fees[chute]
    return result


def check(n, initial, links, fees):
    """Price the initial arrivals, complete circuits and remaining arrivals."""
    first_visit = {}
    charges = []
    chute = links[initial]
    while chute not in first_visit:
        first_visit[chute] = len(charges)
        charges.append(fees[chute])
        chute = links[chute]
    start = first_visit[chute]
    if n <= start:
        return sum(charges[:n])
    laps, tail = divmod(n - start, len(charges) - start)
    return sum(charges[:start + tail]) + laps * sum(charges[start:])

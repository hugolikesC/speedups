"""Two invented telemetry feeds for exact, ordered evaluation after edits."""

from random import Random


def _p95(packet):
    # Nearest rank, in milliseconds. Each byte represents five milliseconds.
    return 5 * sorted(packet)[(95 * len(packet) - 1) // 100]


def _status(service, read):
    packet = read("now/" + service)
    if type(packet) is not bytes or not packet:
        return None
    budget = read("limit/" + service)
    if budget is None:
        budget = read("default")
    if type(budget) is not int or budget < 0:
        return None
    if _p95(packet) <= budget:
        return "ok"
    previous = read("prev/" + service)
    if type(previous) is bytes and previous and _p95(previous) > budget:
        return "sustained"
    return "watch"


def _latency(rng):
    services = [f"svc{i}" for i in range(36)]
    pinned = rng.sample(services, 2)
    levels = {s: rng.randint(21, 51) for s in services}

    def sample(s):
        center = levels[s]
        return bytes(rng.randint(center - 6, center + 6) for _ in range(48))

    initial = {"default": 200}
    current = {}
    for s in services:
        initial["prev/" + s] = sample(s)
        initial["now/" + s] = current[s] = sample(s)
    for s in services[::4]:
        initial["limit/" + s] = 250

    frames = []
    for cycle in range(3):
        # Three services report per refresh. One times out in each sweep.
        order = services.copy()
        rng.shuffle(order)
        timeout = rng.choice(services)
        for start in range(0, len(order), 3):
            delta = {}
            if start == 0 and cycle:
                delta["default"] = 180 if cycle == 1 else 200
                delta["limit/" + services[0]] = None if cycle == 1 else 250
            for s in order[start:start + 3]:
                levels[s] += rng.randint(-4, 4)
                delta["prev/" + s] = current[s]
                current[s] = "timeout" if s == timeout else sample(s)
                delta["now/" + s] = current[s]
            frames.append((delta, pinned + services))
    return "g-latency", _status, initial, frames


def _wait(counter, read):
    packet = read("line/" + counter)
    if type(packet) is not bytes or len(packet) != 2:
        return None
    count, desks = packet
    if not desks:
        return None
    if not count:
        return 0
    seconds = read("pace/" + counter[0])
    if type(seconds) is not int or seconds < 1:
        return None
    return ((count + desks - 1) // desks) * seconds


def _direction(sign, read):
    near, _, other = sign.partition(">")
    if not near or not other:
        return None
    local = _wait(near, read)
    if local == 0:
        return near
    walk = read("walk/" + near[0] + other[0])
    if type(walk) is int and walk >= 0 and (local is None or walk < local):
        remote = _wait(other, read)
        if remote is not None and (local is None or remote + walk < local):
            return other
    return near if local is not None else None


def _signs(rng):
    halls = "ABCD"
    counters = [f"{hall}{i:02d}" for hall in halls for i in range(10)]
    initial = {}
    for i, hall in enumerate(halls):
        initial["pace/" + hall] = rng.randint(15, 30)
        initial["walk/" + hall + hall] = rng.randint(10, 40)
        initial["walk/" + hall + halls[(i + 1) % 4]] = rng.randint(45, 90)

    # Each display compares a nearby counter with a second one, either
    # in the same hall or across a walkway to the next hall.
    signs = []
    lines = {}
    desks = {}
    for i, c in enumerate(counters):
        neighbour = counters[10 * (i // 10) + (i + 1) % 10]
        adjacent = counters[(i + 10) % len(counters)]
        signs.extend((c + ">" + neighbour, c + ">" + adjacent))
        lines[c] = rng.randint(0, 30)
        desks[c] = rng.randint(1, 4)
        initial["line/" + c] = bytes((lines[c], desks[c]))

    frames = []
    for tick in range(36):
        delta = {}
        if tick % 3 == 2:
            desks[rng.choice(counters)] = rng.randint(1, 4)
        for c in counters:
            lines[c] = max(0, lines[c] + rng.randint(-4, 4))
            delta["line/" + c] = bytes((lines[c], desks[c]))
        if tick % 9 == 4:
            delta["line/" + rng.choice(counters)] = None
        if tick % 6 == 5:
            delta["pace/" + rng.choice(halls)] = rng.randint(15, 30)
        frames.append((delta, signs.copy()))
    return "g-signs", _direction, initial, frames


def cases(seed):
    """Return two independent streams, with their frames materialized in order."""
    rng = Random(seed)
    return [_latency(Random(rng.getrandbits(64))), _signs(Random(rng.getrandbits(64)))]

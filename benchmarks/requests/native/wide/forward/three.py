"""Restartable integer smoothing for independent packets of wind observations."""

from random import Random

STATIONS = 768
STEPS = 16
SAMPLES = STATIONS * STEPS


def _compute(q, read, ask):
    current = read(q)
    if current is None or q % STEPS == 0:
        return current
    keep = read(SAMPLES + q // STEPS)
    if keep == 0:
        return current
    previous = ask(q - 1)
    if previous is None:
        return current
    return (previous * keep + current * (4 - keep) + 2) // 4


def _packet(rng):
    value = rng.randrange(30, 1500)
    for _ in range(STEPS):
        value = max(0, value + rng.randrange(-85, 86))
        yield None if rng.randrange(19) == 0 else value


def cases(seed):
    rng = Random(seed)
    initial = tuple(v for _ in range(STATIONS) for v in _packet(rng))
    initial += tuple(rng.choice((0, 1, 2, 2, 3, 3)) for _ in range(STATIONS))
    frames = []
    order = list(range(STATIONS))
    for _ in range(5):
        rng.shuffle(order)
        for start in range(0, STATIONS, 48):
            batch = order[start:start + 48]
            edits = {}
            requests = []
            for station in batch:
                first = station * STEPS
                for i, value in enumerate(_packet(rng), first):
                    edits[i] = value
                if rng.randrange(17) == 0:
                    edits[SAMPLES + station] = rng.randrange(4)
                requests.append(first + STEPS - 1)
            # Include six checkpoints from the packets shown in this batch.
            for station in rng.sample(batch, 6):
                requests.append(station * STEPS + rng.randrange(STEPS - 1))
            frames.append((edits, tuple(requests)))
    return {"weather": (initial, SAMPLES, _compute, frames)}


class _Filter:
    def __init__(self, initial):
        self.values = list(initial)

    def clear(self):
        # The filter recomputes the requested prefix directly.
        pass

    def apply(self, edits, requests):
        values = self.values
        for i, value in edits.items():
            values[i] = value
        result = []
        for q in requests:
            station = q // STEPS
            keep = values[SAMPLES + station]
            if keep == 0 or values[q] is None:
                result.append(values[q])
                continue
            weight = 4 - keep
            previous = None
            for value in values[station * STEPS:q + 1]:
                if previous is None or value is None:
                    previous = value
                else:
                    previous = (previous * keep + value * weight + 2) // 4
            result.append(previous)
        return tuple(result)


def special(initial, count, compute):
    """Trusted packet implementation using a forward numerical recurrence."""
    return _Filter(initial)

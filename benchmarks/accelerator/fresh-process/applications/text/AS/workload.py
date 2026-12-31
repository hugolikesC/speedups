"""Status pattern searches in a synthetic label printer trace."""

from random import Random


_IDLE = b"\x00"
_FEED = b"\x81\x82"
_ALIGN = b"\x81\x82\x84\x88"
_GAP = b"\xff"
_MODES = (_IDLE, _IDLE, _FEED, _FEED, _ALIGN, _GAP)
_LENGTHS = (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64)


def _periodic(rng, cycle, length):
    phase = rng.randrange(len(cycle))
    unit = cycle[phase:] + cycle[:phase]
    return (unit * ((length + len(unit) - 1) // len(unit)))[:length]


def generate(seed, n, q):
    rng = Random(seed)
    log = bytearray()
    events = []
    while len(log) < n:
        cycle = rng.choice(_MODES)
        duration = rng.randint(8, 64) if cycle == _GAP else rng.randint(48, 256)
        log.extend(_periodic(rng, cycle, min(duration, n - len(log))))
        if len(log) < n:
            events.append(len(log))
            log.append(0x40 | rng.randrange(64))  # Six panel flags at a boundary.
    data = bytes(log)

    requests = []
    for _ in range(q):
        view = rng.randrange(4)
        if view < 2:
            right = rng.randrange(n + 1)
            left = max(0, right - rng.choice((16, 64, 256, 1024)))
        elif view == 2:
            left, right = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        else:
            left, right = 0, n

        length = rng.choice(_LENGTHS)
        kind = rng.randrange(10)
        if kind < 6:
            # Copy a trace snippet ending at a selected sample.
            tick = rng.randrange(left, right) if left < right else rng.randrange(n)
            word = data[max(0, tick + 1 - length):tick + 1]
        elif kind == 9 and events:
            start = max(0, rng.choice(events) - length // 2)
            word = data[start:start + length]
        else:
            word = _periodic(rng, rng.choice(_MODES), length)
        requests.append((left, right, word))
    return data, tuple(requests)

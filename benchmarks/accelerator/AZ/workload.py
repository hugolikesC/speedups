"""Best-fit previews for bundles waiting at conveyor stations."""

from functools import cache
from random import Random


def label():
    return "Conveyor bin packing previews"


def score(item):
    """Encode the least feasible slack and the first bin attaining it."""
    height = item & 255
    rooms = item >> 8
    best = 128
    winner = 0
    for lane in range(1, 8):
        slack = (rooms & 255) - height
        if 0 <= slack < best:
            best = slack
            winner = lane
            if slack == 0:
                break
        rooms >>= 8
    return 8 * best + winner if winner else -1


def post(value):
    """Recirculate, route, or route and request a bin exchange."""
    if value < 0:
        return 0
    lane = value & 7
    return lane + 8 if value < 64 else lane


_HIGH = 0x80808080808080
_ONES = 0x01010101010101


def _route(item):
    rooms = item >> 8
    need = (item & 255) * _ONES
    # Each byte holds 128 minus a seven-bit XOR. Only equal bytes keep bit 7.
    exact = (_HIGH - (rooms ^ need)) & _HIGH
    if exact:
        return 8 + ((exact & -exact).bit_length() >> 3)

    # Guard bits prevent borrowing. Toggle them to send negative slack last.
    gaps = (((rooms | _HIGH) - need) ^ _HIGH).to_bytes(7, "little")
    least = min(gaps)
    if least >= 128:
        return 0
    return gaps.index(least) + (9 if least < 8 else 1)


def special(payload):
    """Fuse both stages and memoize by full controller word within this job."""
    route = cache(_route)
    previous = None
    answers = []
    samples = batches = 0
    sampling = True
    for _, items in payload[1]:
        if items == previous:
            answers.append(answers[-1])
            continue
        answers.append(tuple(map(route, items)))
        previous = items
        if sampling:
            samples += len(items)
            batches += 1
            if batches >= 2 and samples >= 256:
                if 6 * route.cache_info().hits < samples:
                    route = _route
                sampling = False
    return tuple(answers)


def _snapshot(stations):
    items = []
    for clearances, queue in stations:
        block = int.from_bytes(bytes(clearances), "little") << 8
        items.extend(block | height for height in queue)
    return (), tuple(items)


def cases(seed):
    rng = Random(seed)
    standard = (8, 16, 24, 32, 40)
    stations = [
        ([8 * rng.randrange(9) for _ in range(7)],
         [rng.choice(standard) for _ in range(12)])
        for _ in range(16)
    ]
    ordinary = [_snapshot(stations)]
    for _ in range(31):
        # A sensor report updates one lane and advances that station's queue.
        for station in rng.sample(range(len(stations)), rng.randint(1, 2)):
            rooms, queue = stations[station]
            lane = rng.randrange(7)
            space = rooms[lane]
            rooms[lane] = 64 if not space else space - 8 * rng.randint(1, min(4, space // 8))
            queue.pop(0)
            queue.append(rng.choice(standard))
        ordinary.append(_snapshot(stations))

    # Separate waves of custom orders, each with its own station snapshots.
    adverse = []
    for _ in range(32):
        wave = [
            ([rng.randint(0, 64) for _ in range(7)],
             [rng.randint(8, 64) for _ in range(rng.randint(8, 14))])
            for _ in range(16)
        ]
        adverse.append(_snapshot(wave))
    return {"ordinary": ((), tuple(ordinary)), "adverse": ((), tuple(adverse))}

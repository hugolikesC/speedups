"""Estimate the travel and handling time for three ordered warehouse picks."""

from random import Random


_PACE = tuple(f"pace_{i}" for i in range(16))
_FRONT = tuple(f"front_{i}" for i in range(16))
_REAR = tuple(f"rear_{i}" for i in range(16))
_PICK = tuple(f"pick_{i}" for i in range(16))
_FIELDS = (_PACE, _FRONT, _REAR, _PICK)
_CROSS = 20  # Tenths of a second per aisle along either cross aisle.
_CLOSED = 2 * 17 * 36000 + 1  # Greater than the largest possible rear route.


def label():
    return "Warehouse cart travel and three picks"


def _setting(rng, kind):
    if kind == 0:
        return rng.randrange(11, 29)
    if kind == 1 and rng.randrange(9) == 0:
        return -1
    if kind == 3:
        return rng.randrange(40, 181)
    return rng.randrange(121)


def _stream(rng, busy):
    initial = tuple((name, _setting(rng, kind))
                    for kind, names in enumerate(_FIELDS) for name in names)
    popular = tuple(16 * aisle + bay for aisle in range(16)
                    for bay in rng.sample(range(16), 3))
    frames = []
    for frame in range(28):
        changes = []
        if frame:
            count = rng.randrange(9, 17) if busy else rng.randrange(4)
            for aisle in rng.sample(range(16), count):
                kind = rng.randrange(3) if busy else rng.choice((0, 1, 2, 3, 3, 3))
                changes.append((_FIELDS[kind][aisle], _setting(rng, kind)))
                if busy and rng.randrange(3) == 0:
                    changes.append((_PICK[aisle], _setting(rng, 3)))

        orders = []
        for _ in range(rng.randrange(192, 257)):
            if orders and rng.randrange(32) == 0:
                orders.append(rng.choice(orders))
                continue
            # Current bin, then three stops in the required packing order.
            route = 0
            for _ in range(4):
                if busy or rng.randrange(20) == 0:
                    location = rng.randrange(256)
                else:
                    location = rng.choice(popular)
                route = (route << 8) | location
            orders.append(route)
        frames.append((tuple(changes), tuple(orders)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _stream(rng, False), "adverse": _stream(rng, True)}


def _leg(u, v, read):
    a, b = u >> 4, v >> 4
    if a == b:
        return abs(u - v) * read(_PACE[a]) if u != v else 0
    p, q = (u & 15) + 1, (v & 15) + 1
    sa, sb = read(_PACE[a]), read(_PACE[b])
    rear_walk = (17 - p) * sa + (17 - q) * sb
    cross = abs(a - b) * _CROSS
    left = read(_FRONT[a])
    if left >= 0:
        right = read(_FRONT[b])
        if right >= 0:
            front = p * sa + q * sb + left + right
            if front <= rear_walk:
                return cross + front
            return cross + min(front, rear_walk + read(_REAR[a]) + read(_REAR[b]))
    return cross + rear_walk + read(_REAR[a]) + read(_REAR[b])


def score(item, read):
    origin = item >> 24
    first, second, last = (item >> 16) & 255, (item >> 8) & 255, item & 255
    return (_leg(origin, first, read) + _leg(first, second, read)
            + _leg(second, last, read) + read(_PICK[first >> 4])
            + read(_PICK[second >> 4]) + read(_PICK[last >> 4]))


def post(value):
    """Reserve whole ten-second slots, rounding up."""
    return (value + 99) // 100


class _Travel(dict):
    """Cache undirected travel under both ordered two-byte keys."""

    __slots__ = ("pace", "front", "rear", "incident")

    def __init__(self, values):
        super().__init__()
        self.pace = [0] * 16
        self.front = [0] * 256
        self.rear = [0] * 256
        self.incident = [set() for _ in range(16)]
        for aisle in range(16):
            self.refresh(aisle, values)

    def refresh(self, aisle, values):
        speed = self.pace[aisle] = values[_PACE[aisle]]
        front, rear = values[_FRONT[aisle]], values[_REAR[aisle]]
        if front < 0:
            front = _CLOSED
        start = aisle * 16
        self.front[start:start + 16] = range(front + speed, front + 17 * speed, speed)
        self.rear[start:start + 16] = range(rear + 16 * speed, rear, -speed)

    def change(self, touched, values):
        # With half the aisles changing, three quarters of uniformly
        # distributed location pairs touch a changed aisle.
        dense = len(touched) >= 8
        if dense:
            self.clear()
            self.incident = [set() for _ in range(16)]
        for aisle in touched:
            if not dense:
                keys = self.incident[aisle]
                for key in keys:
                    self.pop(key, None)
                    self.pop(((key & 255) << 8) | (key >> 8), None)
                keys.clear()
            self.refresh(aisle, values)
        return dense

    def distance(self, u, v):
        a, b = u >> 4, v >> 4
        if a == b:
            return abs(u - v) * self.pace[a]
        via_front = self.front[u] + self.front[v]
        via_rear = self.rear[u] + self.rear[v]
        return abs(a - b) * _CROSS + (via_front if via_front < via_rear else via_rear)

    def __missing__(self, key):
        u, v = key >> 8, key & 255
        value = self.distance(u, v)
        self[key] = self[(v << 8) | u] = value
        # One orientation suffices to remove both. A stale entry at the
        # other endpoint can cause a harmless second removal.
        self.incident[u >> 4].add(key)
        self.incident[v >> 4].add(key)
        return value


def special(payload):
    initial, frames = payload
    values = dict(initial)
    travel = _Travel(values)
    distance = travel.distance
    picks = [values[name] for name in _PICK]
    answers = []
    for changes, items in frames:
        touched = set()
        for name, new in changes:
            if values[name] != new:
                values[name] = new
                aisle = int(name.rsplit("_", 1)[1])
                if name.startswith("pick_"):
                    picks[aisle] = new
                else:
                    touched.add(aisle)
        dense = travel.change(touched, values)
        if dense:
            row = []
            for item in items:
                a, b = item >> 24, (item >> 16) & 255
                c, d = (item >> 8) & 255, item & 255
                total = (distance(a, b) + distance(b, c) + distance(c, d)
                         + picks[b >> 4] + picks[c >> 4] + picks[d >> 4])
                row.append((total + 99) // 100)
            answers.append(tuple(row))
        else:
            answers.append(tuple(
                (travel[item >> 16] + travel[(item >> 8) & 65535] + travel[item & 65535]
                 + picks[(item >> 20) & 15] + picks[(item >> 12) & 15]
                 + picks[(item >> 4) & 15] + 99) // 100
                for item in items
            ))
    return tuple(answers)

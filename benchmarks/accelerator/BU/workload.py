"""Allocate timetable slots for model train trips on two connected loops."""

from random import Random


# Section lengths in millimetres and local speed limits in mm per second.
# The circuits visit 0,1,...,6,0 and 0,7,...,12,0 in section order.
_TRACK = (
    (1200, 240), (760, 160), (1550, 250), (940, 170),
    (1800, 260), (620, 135), (1100, 220),
    (850, 155), (1320, 205), (1050, 165), (1680, 245),
    (710, 150), (1250, 215), (980, 180),
)


def label():
    return "Model train timetable slots on two loops"


def _request(speed, closure, origin, target):
    return (speed << 12) | (closure << 8) | (origin << 4) | target


def _legs(a, b):
    """Each leg gives a loop base and one half-open arc of section indices."""
    if a == b:
        return ()
    if b < a:
        a, b = b, a
    if b <= 6:
        return ((0, a, b),)
    if a == 0:
        return ((7, 7, b + 1),)
    if a >= 7:
        return ((7, a + 1, b + 1),)
    return ((0, 0, a), (7, 7, b + 1))


def _duration(start, end, speed):
    total = 0
    for length, limit in _TRACK[start:end]:
        rate = speed if speed < limit else limit
        total += (100 * length + rate - 1) // rate
    return total


def score(item):
    """Minimum running time in hundredths of a second."""
    speed = item >> 12
    closed = ((item >> 8) & 15) - 1
    total = 0
    for base, left, right in _legs((item >> 4) & 15, item & 15):
        if left <= closed < right:
            total += _duration(base, left, speed) + _duration(right, base + 7, speed)
        elif base <= closed < base + 7:
            total += _duration(left, right, speed)
        else:
            direct = _duration(left, right, speed)
            other = _duration(base, left, speed) + _duration(right, base + 7, speed)
            total += min(direct, other)
    return total


def post(value):
    """Reserve enough whole five-second timetable slots for one trip."""
    return (value + 499) // 500


class _Trips(dict):
    """One board's exact answers, with geometry and running times shared."""

    __slots__ = ("paths", "times", "limit")

    def __init__(self):
        self.paths = [None] * 256
        self.limit = max(cap for _, cap in _TRACK)
        self.times = [None] * (self.limit + 1)

    def __missing__(self, item):
        path = self.paths[item & 255]
        if path is None:
            a, b = (item >> 4) & 15, item & 15
            path = _legs(a, b)
            self.paths[item & 255] = self.paths[(b << 4) | a] = path

        speed = min(item >> 12, self.limit)
        prefix = self.times[speed]
        if prefix is None:
            prefix = [0]
            for length, cap in _TRACK:
                rate = speed if speed < cap else cap
                prefix.append(prefix[-1] + (100 * length + rate - 1) // rate)
            self.times[speed] = prefix

        closed = ((item >> 8) & 15) - 1
        total = 0
        for base, left, right in path:
            inside = prefix[right] - prefix[left]
            outside = prefix[base + 7] - prefix[base] - inside
            if base <= closed < base + 7:
                total += outside if left <= closed < right else inside
            else:
                total += inside if inside < outside else outside
        answer = post(total)
        self[item] = answer
        return answer


def special(payload):
    _, frames = payload
    lookup = _Trips().__getitem__
    return tuple(tuple(map(lookup, items)) for _, items in frames)


def _timetable(pick):
    # Two locals and two limited-stop connections repeat over several turns.
    services = (
        ((0, 1, 2, 3, 4, 5, 6), 90 + pick(41)),
        ((0, 12, 11, 10, 9, 8, 7), 95 + pick(41)),
        ((0, 1 + pick(3), 4 + pick(3), 10 + pick(3), 7 + pick(3)), 165 + pick(81)),
        ((0, 7 + pick(3), 10 + pick(3), 4 + pick(3), 1 + pick(3)), 155 + pick(81)),
    )
    frames = []
    for _ in range(32):
        turns = 5 + pick(3)
        exception = pick(turns), pick(len(services))
        work_turn = pick(turns) if pick(3) == 0 else -1
        items = []
        for turn in range(turns):
            closed = 1 + pick(14) if turn == work_turn else 0
            for train, (stops, speed) in enumerate(services):
                if (turn, train) == exception:
                    speed -= 10 + pick(31)
                    if pick(2):
                        omit = 1 + pick(len(stops) - 1)
                        stops = stops[:omit] + stops[omit + 1:]
                here = stops[0]
                for there in stops[1:] + stops[:1]:
                    items.append(_request(speed, closed, here, there))
                    here = there
        frames.append(((), tuple(items)))
    return (), tuple(frames)


def _open_running(pick):
    # Visiting models have independent speed settings and flexible stops.
    frames = []
    for _ in range(32):
        closed = 1 + pick(14) if pick(4) else 0
        items = []
        for _ in range(24):
            speed = 60 + pick(241)
            here = pick(13)
            for _ in range(5 + pick(4)):
                there = (here + 1 + pick(12)) % 13
                items.append(_request(speed, closed, here, there))
                here = there
        frames.append(((), tuple(items)))
    return (), tuple(frames)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {"ordinary": _timetable(pick), "adverse": _open_running(pick)}

"""Preview one community hall room and a wait-list allowance per request."""

from random import Random


def label():
    return "Community hall room offers"


# Four usable seat counts in room preference order. Zero means unavailable.
_LAYOUTS = (
    (16, 16, 32, 64), (20, 20, 32, 64), (24, 24, 40, 72), (12, 24, 24, 48),
    (0, 16, 32, 64), (16, 0, 32, 64), (18, 18, 0, 54), (24, 24, 44, 0),
)
_PARTIES = (6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 32, 36, 40, 48, 56, 64)


def _pick(rng, n):
    return int(rng.random() * n)


def _pack(size, rooms):
    a, b, c, d = rooms
    return size | (a << 8) | (b << 16) | (c << 24) | (d << 32)


def _regular(rng):
    return _pack(_PARTIES[_pick(rng, len(_PARTIES))], _LAYOUTS[_pick(rng, len(_LAYOUTS))])


def _calendar(rng):
    # Six weeks of six days with five time slots per day.
    week = [_regular(rng) for _ in range(30)]
    course = _pick(rng, len(week))
    week[course] = _pack(16, (16, 16, 32, 64))
    plan = week * 6
    for i in range(len(plan)):
        if i % 30 != course and rng.random() < 0.35:
            plan[i] = _regular(rng)
    frames = [((), tuple(plan))]

    # One additional registration for the next class.
    plan[course] += 1
    frames.append(((), tuple(plan)))
    for _ in range(30):
        for _ in range(1 + _pick(rng, 5)):
            i = _pick(rng, len(plan))
            size = plan[i] & 255
            if rng.random() < 0.75:
                change = (-4, -1, 1, 4)[_pick(rng, 4)]
                plan[i] += max(-size, min(change, 255 - size))
            else:
                plan[i] = _pack(size, _LAYOUTS[_pick(rng, len(_LAYOUTS))])
        frames.append(((), tuple(plan)))
    return (), tuple(frames)


def _travelling_fair(rng):
    # Each intake sheet covers fresh proposals with temporary room layouts.
    frames = []
    for _ in range(32):
        sheet = []
        for _ in range(96 + _pick(rng, 97)):
            a = 10 + _pick(rng, 21)
            b = a if rng.random() < 0.5 else 10 + _pick(rng, 21)
            rooms = [a, b, 24 + _pick(rng, 33), 48 + _pick(rng, 53)]
            if rng.random() < 0.25:
                rooms[_pick(rng, 4)] = 0
            sheet.append(_pack(4 + _pick(rng, 97), rooms))
        frames.append(((), tuple(sheet)))
    return (), tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _calendar(rng), "adverse": _travelling_fair(rng)}


def score(item):
    """Encode unused seats and a zero-based best-fit room, or -1."""
    size = item & 255
    if not size:
        return -1
    chosen = -1
    smallest = 256
    for room in range(4):
        item >>= 8
        seats = item & 255
        if size <= seats < smallest:
            smallest = seats
            chosen = room
    return -1 if chosen < 0 else 4 * (smallest - size) + chosen


def post(value):
    """Keep the room and offer at most two extra groups of four seats."""
    if value < 0:
        return 0
    return 1 + value % 4 + 4 * min(2, value // 16)


def _single(layout, size):
    # Fuse the comparison and the wait-list rule on a cold layout.
    if not size:
        return 0
    best, room = layout & 255, 1
    if best < size:
        best = 256
    b = (layout >> 8) & 255
    c = (layout >> 16) & 255
    d = (layout >> 24) & 255
    if size <= b < best:
        best, room = b, 2
    if size <= c < best:
        best, room = c, 3
    if size <= d < best:
        best, room = d, 4
    if best == 256:
        return 0
    spare = best - size
    return room + (8 if spare >= 8 else 4 if spare >= 4 else 0)


def _compile(layout, bands):
    # Each distinct capacity adds exactly one range of winning party sizes.
    offers = sorted(((layout >> (8 * i)) & 255, i) for i in range(4))
    answers = bytearray(256)
    previous = 0
    for capacity, room in offers:
        if capacity > previous:
            answers[previous + 1:capacity + 1] = bands[room][previous - capacity:]
            previous = capacity
    return bytes(answers)


def special(payload):
    _, frames = payload
    # For a room with 255 seats the last four sizes leave no spare group,
    # the previous four leave one, and all smaller sizes allow two.
    bands = tuple(bytes((r + 8,)) * 247 + bytes((r + 4,)) * 4 + bytes((r,)) * 4
                  for r in range(1, 5))
    plans = {}
    output = []
    for _, items in frames:
        frame = []
        for item in items:
            layout = item >> 8
            plan = plans.get(layout)
            if plan is None:
                plans[layout] = b""
                frame.append(_single(layout, item & 255))
            else:
                if not plan:
                    plans[layout] = plan = _compile(layout, bands)
                frame.append(plan[item & 255])
        output.append(tuple(frame))
    return tuple(output)

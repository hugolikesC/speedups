"""Recommend meeting rooms by the time their missing equipment is available."""

from random import Random


_FIELDS = ("open", "camera", "speaker", "adapter")
_LIMIT = 6
_SHOW = 6


def label():
    return "Meeting room equipment loans"


def k():
    return _SHOW


def score(item, read):
    """Minutes remaining before the first required resource becomes unavailable."""
    suffix = "_" + str(item >> 3)
    minutes = read("open" + suffix)
    if minutes and item & 1:
        minutes = min(minutes, read("camera" + suffix))
    if minutes and item & 2:
        minutes = min(minutes, read("speaker" + suffix))
    if minutes and item & 4:
        minutes = min(minutes, read("adapter" + suffix))
    return minutes


def post(value):
    """Allow five minutes for setup, then offer up to six whole quarter hours."""
    if value < 20:
        return 0
    if value >= 95:
        return _LIMIT
    return (value - 5) // 15


def _refresh(table, zone, grades):
    # A monotone conversion commutes with taking the shortest availability.
    access, camera, speaker, adapter = grades
    c = min(access, camera)
    s = min(access, speaker)
    cs = min(c, s)
    a = min(access, adapter)
    start = zone * 8
    table[start:start + 8] = bytes((access, c, s, cs, a, min(a, c),
                                    min(a, s), min(a, cs)))


def _pick(levels):
    winners = []
    find = levels.find
    for level in range(_LIMIT, -1, -1):
        i = find(level)
        while i >= 0:
            winners.append(i)
            if len(winners) == _SHOW:
                return tuple(winners), level == _LIMIT
            i = find(level, i + 1)
    raise ValueError("too few rooms")


def special(payload):
    initial, frames = payload
    zones = {}
    address = {}
    for field, value in initial:
        kind, number = field.split("_")
        zone = int(number)
        part = _FIELDS.index(kind)
        if zone not in zones:
            zones[zone] = [0] * 4
        zones[zone][part] = post(value)
        address[field] = zone, part

    table = bytearray(256)
    dirty = zones.copy()
    previous = packed = proof = reply = None
    ceiling = False
    out = []
    for changes, items in frames:
        for field, value in changes:
            zone, part = address[field]
            grade = post(value)
            grades = zones[zone]
            if grade != grades[part]:
                grades[part] = grade
                dirty[zone] = grades

        if items != previous:
            previous = items
            packed = bytes(items)
        elif not dirty:
            out.append(reply)
            continue

        for zone, grades in dirty.items():
            _refresh(table, zone, grades)
        dirty.clear()

        # With six maximum-grade rooms, no later position can displace one.
        if ceiling and packed[:len(proof)].translate(table) == proof:
            out.append(reply)
            continue
        levels = packed.translate(table)
        if ceiling or levels != proof:
            reply, ceiling = _pick(levels)
            proof = levels[:reply[-1] + 1] if ceiling else levels
        out.append(reply)
    return tuple(out)


def _minutes(draw, component, busy):
    if component == 0:
        return 0 if draw(24) == 0 else 5 * (8 + draw(23 if busy else 36))
    if draw(5 if busy else 9) == 0:
        return 0
    return 5 * (1 + draw(23 if busy else 36))


def _change(draw, zone, component, busy):
    field = _FIELDS[component] + "_" + str(zone)
    return field, _minutes(draw, component, busy)


def _room(draw, zone):
    # Different rooms often need the same combination of portable equipment.
    mask = (0, 1, 1, 2, 2, 3, 3, 4, 5, 6, 7)[draw(11)]
    return zone * 8 + mask


def _job(draw, busy):
    route = list(range(16))
    initial = tuple(_change(draw, zone, part, busy)
                    for zone in route for part in range(4))
    rooms = [[_room(draw, zone) for _ in range(10 + draw(5))] for zone in route]
    frames = []
    for turn in range(32):
        changes = []
        if busy:
            # A workshop reshuffle replaces several equipment reservations
            # together. Each group brings a different room preference order.
            if turn:
                for zone in route:
                    if draw(4):
                        for part in range(4):
                            if part or draw(5) == 0:
                                changes.append(_change(draw, zone, part, True))
            choices = [room for zone in route for room in rooms[zone]]
            for i in range(len(choices) - 1, 0, -1):
                j = draw(i + 1)
                choices[i], choices[j] = choices[j], choices[i]
            items = tuple(choices[:len(choices) - draw(41)])
        else:
            # A facilities desk follows a walking route, with occasional
            # releases, withdrawals and changes of starting point.
            if turn and turn % 5 == 0:
                shift = 1 + draw(4)
                route = route[shift:] + route[:shift]
            if turn and turn % 4 == 0:
                zone = route[draw(4)]
                group = rooms[zone]
                group.insert(draw(len(group) + 1), _room(draw, zone))
            if turn and turn % 9 == 0:
                group = rooms[route[draw(16)]]
                group.pop(draw(len(group)))
            if turn % 10:
                zone = route[draw(4 if draw(3) else 16)]
                part = draw(4)
                changes.append(_change(draw, zone, part, False))
                if draw(4) == 0:
                    other = (part + 1 + draw(3)) % 4
                    changes.append(_change(draw, zone, other, False))
            items = tuple(room for zone in route for room in rooms[zone])
        frames.append((tuple(changes), items))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    return {"ordinary": _job(draw, False), "adverse": _job(draw, True)}

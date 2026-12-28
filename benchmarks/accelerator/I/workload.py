"""Rank garden centre display rows by their current rain badges."""
from random import Random


_BAYS = "ABCDEFGHIJKLMNOP"


def label():
    return "Garden centre rain display"


def k():
    return 8


def score(item, read):
    """Twice the estimated wetness percentage, before badge rounding."""
    zone, cover = divmod(item, 4)
    bay = _BAYS[zone]
    if cover == 3:
        cover = 2 if read(bay + "_awning") else 0
    if cover == 0:
        return 2 * read(bay + "_open")
    if cover == 2:
        return 2 * read(bay + "_roof")
    return read(bay + "_open") + read(bay + "_roof")


def post(value):
    """Round to the nearest quarter of the scale, with ties rounded up."""
    return (value + 25) // 50


def _bay_rows(rng):
    rows = []
    for zone in range(len(_BAYS)):
        covers = [0, 1, 2, 3] * 3
        rng.shuffle(covers)
        rows.append(tuple(4 * zone + c for c in covers))
    return rows


def _ordinary(rng):
    count = len(_BAYS)
    start = rng.randrange(count)
    awnings = [rng.randrange(2) for _ in _BAYS]
    fields = []
    for i, bay in enumerate(_BAYS):
        wet = (i - start) % count < 3
        fields.extend(((bay + "_open", rng.randint(88, 100) if wet else rng.randint(55, 84)),
                       (bay + "_roof", rng.randint(5, 40)),
                       (bay + "_awning", awnings[i])))
    layout = [item for row in _bay_rows(rng) for item in row]
    frames = [((), tuple(layout))]
    for _ in range(31):
        event = rng.randrange(10)
        if event < 5:
            # The shower advances along a circular path through the bays.
            ahead = (start + 3) % count
            changes = ((_BAYS[start] + "_open", rng.randint(55, 84)),
                       (_BAYS[ahead] + "_open", rng.randint(88, 100)))
            start = (start + 1) % count
        elif event < 7:
            i = (start + rng.randrange(3)) % count
            awnings[i] = 1 - awnings[i]
            changes = ((_BAYS[i] + "_awning", awnings[i]),)
        elif event < 9:
            changes = ((rng.choice(_BAYS) + "_roof", rng.randint(5, 40)),)
        else:
            changes = ()
        frames.append((changes, tuple(layout)))
    return tuple(fields), tuple(frames)


def _snapshot(rng):
    fields = []
    for bay in _BAYS:
        exposed = rng.randint(40, 100)
        fields.extend(((bay + "_open", exposed),
                       (bay + "_roof", rng.randint(0, min(62, exposed))),
                       (bay + "_awning", rng.randrange(2))))
    return tuple(fields)


def _adverse(rng):
    # Replay whole station snapshots on different kiosk routes.
    initial = _snapshot(rng)
    rows = _bay_rows(rng)
    frames = []
    for i in range(32):
        route = rng.sample(range(len(rows)), rng.randint(8, len(rows)))
        items = tuple(item for zone in route for item in rows[zone])
        frames.append((_snapshot(rng) if i else (), items))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _ordinary(rng), "adverse": _adverse(rng)}


def _leaders(badges, count):
    result = []
    find = badges.find
    for level in range(4, -1, -1):
        pos = find(level)
        while pos >= 0:
            result.append(pos)
            if len(result) == count:
                return tuple(result)
            pos = find(level, pos + 1)
    return tuple(result)


def special(payload):
    """Maintain one translation table and one rank boundary for this job."""
    initial, frames = payload
    channels = {"open": 0, "roof": 1, "awning": 2}
    readings = [[0, 0, 0] for _ in _BAYS]
    location = {}
    dirty = {}
    for field, value in initial:
        zone, channel = _BAYS.index(field[0]), channels[field[2:]]
        location[field] = zone, channel
        readings[zone][channel] = value
        dirty[zone] = None

    table = bytearray(256)
    count = k()
    answers = []
    previous = None
    for changes, items in frames:
        for field, value in changes:
            zone, channel = location[field]
            if readings[zone][channel] != value:
                readings[zone][channel] = value
                dirty[zone] = None

        refresh = items != previous
        if refresh:
            layout = bytes(items)
            previous = items

        for zone in dirty:
            exposed, roof, deployed = readings[zone]
            outside, covered = post(2 * exposed), post(2 * roof)
            row = bytes((outside, post(exposed + roof), covered,
                         covered if deployed else outside))
            start = 4 * zone
            if not refresh:
                # A tie with the old last winner matters only up to its position.
                for code, new in enumerate(row, start):
                    old = table[code]
                    if old == new:
                        continue
                    best = max(old, new)
                    if best < cutoff:
                        continue
                    stop = edge if best == cutoff else len(layout)
                    if layout.find(code, 0, stop) >= 0:
                        refresh = True
                        break
            table[start:start + 4] = row
        dirty.clear()

        if refresh:
            badges = layout.translate(table)
            answer = _leaders(badges, count)
            cutoff, edge = badges[answer[-1]], answer[-1] + 1
        answers.append(answer)
    return tuple(answers)

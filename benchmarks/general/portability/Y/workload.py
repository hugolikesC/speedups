"""One-seat fare quotes for a synthetic transit network."""

from random import Random


_LOOP = 0x00000FF
_BUS = 0x000FF00
_METRO = 0x00F0000
_EXPRESS = 0x0F00000
_CAP = 1200


def compute(row):
    """Return line number, posted fare and amount due, in cents."""
    shared = row[1] & row[4]
    if not shared:
        return -1, 0, 0
    if shared & _LOOP:
        return (shared & -shared).bit_length() - 1, 0, 0

    candidates = shared & _BUS
    fare = 225 if candidates else 900
    if shared & (_METRO | _EXPRESS):
        minute = row[6]
        peak = 420 <= minute < 540 or 960 <= minute < 1080
        if shared & _METRO:
            metro = 150 + 50 * abs(row[2] - row[5]) + 25 * peak
            if metro < fare:
                fare = metro
                candidates = shared & _METRO
        if shared & _EXPRESS:
            express = 325 + 50 * peak
            if express < fare:
                fare = express
                candidates = shared & _EXPRESS

    # Premium coaches are outside the transfer and daily cap system.
    if not candidates:
        return (shared & -shared).bit_length() - 1, 900, 900
    line = (candidates & -candidates).bit_length() - 1
    return line, fare, min(_CAP - row[8], max(0, fare - row[7]))


def special(rows, requests):
    """Start at the lowest common line. Only adjacent paid tiers can beat it."""
    out = []
    for row in rows:
        mask = row[1] & row[4]
        line = (mask & -mask).bit_length() - 1
        if line < 8:  # Includes -1 for an empty intersection.
            out.append((line, 0, 0))
            continue
        if line >= 24:
            out.append((line, 900, 900))
            continue

        if line < 16 and not mask & _METRO:
            fare = 225
        else:
            t = row[6]
            peak = 420 <= t < 540 or 960 <= t < 1080
            if line >= 20:
                fare = 375 if peak else 325
            else:
                fare = (175 if peak else 150) + 50 * abs(row[2] - row[5])
                if line < 16:
                    if fare >= 225:
                        fare = 225
                    else:
                        rail = mask & _METRO
                        line = (rail & -rail).bit_length() - 1
                elif mask & _EXPRESS and fare > (375 if peak else 325):
                    express = mask & _EXPRESS
                    line = (express & -express).bit_length() - 1
                    fare = 375 if peak else 325

        due = fare - row[7]
        if due < 0:
            due = 0
        elif due > _CAP - row[8]:
            due = _CAP - row[8]
        out.append((line, fare, due))
    return tuple(out)


def _stops():
    # Ten platforms per district. The first two are interchange hubs.
    stops = []
    for z in range(8):
        for p in range(10):
            lines = 0
            if p < 4:
                lines |= 1 << z
            if z < 7 and p in (0, 2, 4, 6):
                lines |= 1 << (8 + z)
            if z > 0 and p in (0, 3, 5, 7):
                lines |= 1 << (7 + z)
            if 2 <= z <= 5 and p in (1, 2, 4, 5):
                lines |= 1 << 15
            if p < 6:
                lines |= 1 << (16 + p % 4)
            if p == 0:
                lines |= 1 << (17 + z % 3)
            if p in (0, 1, 6, 7):
                lines |= 1 << (20 + (z + p) % 4)
            if p in (0, 1, 8, 9):
                lines |= 1 << (24 + p % 2)
            stops.append((1000 + 10 * z + p, lines, z))
    return tuple(stops)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def other(pool, origin):
        dest = pool[pick(len(pool))]
        while dest == origin:
            dest = pool[pick(len(pool))]
        return dest

    stops = _stops()
    lines = tuple(tuple(s for s in stops if s[1] & (1 << i)) for i in range(26))
    boardings = tuple((s, line) for line in lines for s in line)
    ordinary = []
    for _ in range(384):
        origin, line = boardings[pick(len(boardings))]
        dest = other(stops if pick(8) == 0 else line, origin)
        minute = 300 + pick(1140)
        spent = 75 * pick(17) if pick(2) else 0
        credit = min(225, spent) if spent and pick(3) == 0 else 0
        ordinary.append(origin + dest + (minute, credit, spent))

    # A fare audit samples interchanges around every peak boundary.
    hubs = tuple(stop for stop in stops if stop[0] % 10 < 2)
    audit = []
    for _ in range(384):
        origin = hubs[pick(len(hubs))]
        dest = other(hubs, origin)
        minute = (420, 540, 960, 1080)[pick(4)] + pick(31) - 15
        spent = 5 * pick(241)
        credit = min(spent, 5 * pick(46))
        audit.append(origin + dest + (minute, credit, spent))
    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(audit), ())}

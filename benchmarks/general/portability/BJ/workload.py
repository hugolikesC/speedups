"""Preview the oldest waiting parcel in each requested sorting lane."""

from random import Random


def project(row):
    _, mode, route, booked, revision, minutes = row
    if mode == 2:
        return 25
    priority = booked if revision == -1 else revision
    if mode == 0:
        return 1 + 2 * route + (1 if minutes <= 15 else priority)
    return 17 + 2 * route + (1 if minutes <= 30 else priority)


def special(rows, requests):
    # A backwards scan makes the last write for a lane its earliest arrival.
    first = [-1] * 26
    for i in range(len(rows) - 1, -1, -1):
        _, mode, route, booked, revision, minutes = rows[i]
        if mode == 2:
            first[25] = i
            continue
        if mode == 0:
            base, cutoff = 1, 15
        else:
            base, cutoff = 17, 30
        if minutes <= cutoff:
            priority = 1
        else:
            priority = booked if revision < 0 else revision
        first[base + 2 * route + priority] = i
    return tuple(first[lane] if 1 <= lane <= 25 else -1 for lane in requests)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def parcel(ticket, mode, route, minutes):
        booked = 1 if pick(5) == 0 else 0
        revision = 1 - booked if pick(8) == 0 else -1
        return ticket, mode, route, booked, revision, minutes

    def panel():
        # The main panel and a second view of the rush lanes share a snapshot.
        order = list(range(1, 26))
        for i in range(24, 0, -1):
            j = pick(i + 1)
            order[i], order[j] = order[j], order[i]
        return tuple(order) + tuple(range(2, 25, 2))

    # One van route has already cleared its backlog.
    cleared = pick(8)
    active = tuple(r for r in range(8) if r != cleared)
    mixed = []
    for i in range(720 + pick(241)):
        choice = pick(100)
        if choice < 68:
            mode, route, minutes = 0, active[pick(7)], 1 + pick(150)
        elif choice < 92:
            mode, route, minutes = 1, pick(4), 1 + pick(180)
        else:
            mode, route, minutes = 2, -1, -1
        mixed.append(parcel(i + 1, mode, route, minutes))
    ordinary = tuple(mixed), panel()

    # A late trailer was unloaded first. Locker and counter parcels follow.
    late = []
    for i in range(1100 + pick(301)):
        late.append(parcel(i + 1, 0, pick(8), pick(16)))
    for _ in range(150 + pick(101)):
        late.append(parcel(len(late) + 1, 1, pick(4), 10 + pick(111)))
    for _ in range(12 + pick(25)):
        late.append(parcel(len(late) + 1, 2, -1, -1))
    return {"ordinary": ordinary, "adverse": (tuple(late), panel())}

from random import Random


TITLE = "Bus frequency changes by effective minute and route"
DESCRIPTION = (
    "A newest-first feed of bus headway changes is sorted by increasing effective "
    "minute and then route number, keeping opposite directions in feed order on ties."
)


def make(n, seed):
    rng = Random(seed)
    rows = []
    minute = 365 * 24 * 60
    for i in range(n):
        if i % 16 == 15:
            # Coordinate both directions or the paired route on the same corridor.
            _, route, direction, _ = rows[-1]
            if rng.randrange(2):
                direction = "outbound" if direction == "inbound" else "inbound"
            else:
                route += 1 if route % 2 else -1
        else:
            minute -= 5 * rng.randint(1, 12)
            route = rng.randint(1, 180)
            direction = rng.choice(("inbound", "outbound"))
        headway = rng.choice((5, 6, 8, 10, 12, 15, 20, 30))
        rows.append((minute, route, direction, headway))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None

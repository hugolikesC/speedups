"""Locate the first dispatch line for each operating day and directed route."""

from random import Random


def project(row):
    # Minute zero is midnight. The dispatch desk rolls over at 04:00.
    day = (row[0] - 240) // 1440 + 1
    return day * 10000 + row[2] * 100 + row[3]


def special(rows, requests):
    """Index first occurrences, skipping consecutive identical route inputs."""
    if not requests:
        return ()
    first = {}
    last = None
    for i, row in enumerate(rows):
        if (last is not None and row[0] == last[0]
                and row[2] == last[2] and row[3] == last[3]):
            continue
        first.setdefault(project(row), i)
        last = row
    return tuple(first.get(key, -1) for key in requests)


def cases(seed):
    rng = Random(seed)
    rows = []
    tickets = []
    dispatch_id = 0

    def pick(n):
        return rng.getrandbits(32) % n

    def lateral():
        # A direct transfer between two different branches, bypassing hub 1.
        source = 2 + pick(9)
        dest = 2 + pick(8)
        if dest >= source:
            dest += 1
        return source, dest

    def dispatches(day, count, diverted):
        nonlocal dispatch_id
        for j in range(count):
            dispatch_id += 1
            if diverted:
                source, dest = lateral()
            else:
                source, dest = 1, 2 + pick(9)
                if pick(4) == 0:
                    source, dest = dest, source
            minute = 240 + (day - 1) * 1440 + pick(1440)
            for _ in range(3 + pick(5)):
                sku = 100000 + pick(900000)
                cartons = 1 + pick(48)
                rows.append((minute, dispatch_id, source, dest, sku, cartons))
            # The audit desk receives a sample of the original booking forms.
            if j % (2 if diverted else 3) == 0:
                tickets.append(day * 10000 + source * 100 + dest)

    for day in range(1, 9):
        dispatches(day, 12, False)
        if day == 4:
            # A canceled booking still has paperwork but no dispatch lines.
            source, dest = lateral()
            tickets.append(day * 10000 + source * 100 + dest)

    ordinary = tuple(sorted(rows)), tuple(tickets)
    dispatches(7, 36, True)
    dispatches(8, 44, True)
    adverse = tuple(sorted(rows)), tuple(tickets)
    return {"ordinary": ordinary, "adverse": adverse}

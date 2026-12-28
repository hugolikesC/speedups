"""Match a rental return manifest against uploaded barcode scans."""

from random import Random


def project(row):
    """Local readers send the serial alone. Other readers send the full tag."""
    return row[1] * 100_000 + row[3] if row[2] else row[3]


def special(rows, requests):
    """Build an index of the first uploaded occurrence of each rental tag."""
    first = {}
    remember = first.setdefault
    for i, (_, depot, local, scan, _) in enumerate(rows):
        remember(depot * 100_000 + scan if local else scan, i)
    lookup = first.get
    return tuple(lookup(tag, -1) for tag in requests)


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    audit = 11 + draw(8)
    cutoff = 90 + draw(60)
    uploads = []

    def record(minute, depot, home, serial, local, stage):
        scan = serial if local else home * 100_000 + serial
        interval = 30 if local else 5
        batch = ((minute + interval - 1) // interval) * interval
        uploads.append((batch, (minute, depot, local, scan, stage)))

    for home in range(11, 19):
        # Draw each depot's due list without replacement, before taking scans.
        pool = list(range(1, 10_001))
        due = []
        for _ in range(72 + draw(9)):
            k = draw(len(pool))
            due.append(pool[k])
            pool[k] = pool[-1]
            pool.pop()
        if home == audit:
            manifest = tuple(sorted(home * 100_000 + serial for serial in due))

        # A few rentals are still out. Some returns arrive at another depot.
        outstanding = 2 + draw(7)
        for j, serial in enumerate(due[:-outstanding]):
            depot = home
            if j and draw(10) == 0:
                depot = 11 + (home - 11 + 1 + draw(7)) % 8
            minute = draw(540)
            local = int(depot == home and draw(3) == 0)
            record(minute, depot, home, serial, local, 0)
            if j == 0 or draw(4):
                # A second reader scans the item as it goes back on the rack.
                rack_local = 1 - local if depot == home else 0
                record(minute + 1 + draw(45), depot, home, serial, rack_local, 1)

    uploads.sort(key=lambda entry: (entry[0], entry[1][0]))
    ordinary = tuple(row for _, row in uploads)
    # Only the audited depot loses its connection. Remote returns still arrive.
    adverse = tuple(row for batch, row in uploads if row[1] != audit or batch <= cutoff)
    return {"ordinary": (ordinary, manifest), "adverse": (adverse, manifest)}

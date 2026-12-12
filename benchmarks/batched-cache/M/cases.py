"""Synthetic train connections and parcel scans with fixed rules per stream."""

from random import Random


# Each invented line has a first minute, exclusive end, off-peak spacing,
# peak spacing and Sunday spacing. Zero means no Sunday service.
LINES = (
    (330, 1365, 20, 10, 30),
    (310, 1420, 15, 8, 20),
    (385, 1260, 25, 12, 0),
    (360, 1320, 30, 15, 45),
    (305, 1410, 12, 6, 24),
    (370, 1305, 20, 12, 30),
    (355, 1350, 18, 9, 0),
    (315, 1400, 15, 10, 30),
    (410, 1275, 40, 20, 60),
    (340, 1380, 20, 8, 40),
)


def connection(request):
    """First usable departure in minutes after midnight, or None."""
    if len(request) != 13 or not request.isascii():
        return None
    fields = request.split("/")
    if tuple(map(len, fields)) != (2, 4, 2, 2):
        return None
    day, arrival, route, walk = fields
    if not (arrival + route + walk).isdigit():
        return None
    arrival, route, walk = int(arrival), int(route), int(walk)
    if route >= len(LINES) or arrival >= 1440:
        return None

    start, end, quiet, peak, sunday = LINES[route]
    if day == "wd":
        windows = ((start, 540, peak), (540, 930, quiet),
                   (930, 1140, peak), (1140, end, quiet))
    elif day == "sa":
        windows = ((start + 30, end, quiet + 5),)
    elif day == "su" and sunday:
        windows = ((start + 75, end - 60, sunday),)
    else:
        return None

    ready = arrival + walk
    for lo, hi, interval in windows:
        if ready >= hi:
            continue
        steps = max(0, (ready - lo + interval - 1) // interval)
        departure = lo + steps * interval
        if departure < hi:
            return departure if departure <= arrival + 35 else None
    return None


def _passengers(rng):
    batches = []
    for day in ("wd", "sa", "su"):
        for scheduled in (355, 510, 735, 970, 1125, 1310):
            pulse = scheduled + rng.randrange(-6, 7)
            popular = rng.sample(range(len(LINES)), 3)
            # Two trains arrive together. The third follows shortly after.
            for arrival in (pulse, pulse, pulse + rng.randrange(2, 10)):
                train = []
                for _ in range(rng.randrange(18, 44)):
                    route = (rng.choice(popular) if rng.random() < 0.7
                             else rng.randrange(len(LINES)))
                    walk = rng.choice((4, 6, 6, 6, 6, 9, 12))
                    train.append(f"{day}/{arrival:04d}/{route:02d}/{walk:02d}")
                batches.append(train)
    return batches


def sort_belt(ticket):
    """Decode an internal parcel label. A bad check field means rescan."""
    if len(ticket) != 21 or not ticket.isascii():
        return None
    fields = ticket.split("-")
    if tuple(map(len, fields)) != (3, 1, 5, 6, 2):
        return None
    district, service, grams, serial, check = fields
    payload = district + service + grams + serial
    if not payload.isdigit() or not check.isdigit() or service not in ("0", "1", "2"):
        return None
    if int(payload) % 97 != int(check):
        return None
    if service == "2" or int(grams) > 18000:
        return b"M"
    return (("P" if service == "1" else "S") + district[0]).encode("ascii")


def _scans(rng):
    serial = rng.randrange(100000, 900000)
    batches = []
    for _ in range(7):
        audit = []
        for _ in range(6):
            tray, issued = [], []
            for _ in range(rng.randrange(30, 55)):
                serial += 1
                district = rng.randrange(100, 1000)
                service = rng.choice((0, 0, 0, 0, 1, 1, 2))
                grams = rng.randrange(80, 12000 if rng.random() < 0.9 else 30000)
                fields = f"{district}-{service}-{grams:05d}-{serial}"
                check = int(fields.replace("-", "")) % 97
                ticket = f"{fields}-{check:02d}"
                issued.append(ticket)
                if rng.random() < 0.025:
                    # A misread check field is followed by a clean scan.
                    error = (check + rng.randrange(1, 97)) % 97
                    tray.append(f"{fields}-{error:02d}")
                tray.append(ticket)
                if rng.random() < 0.06:
                    tray.append(ticket)
            batches.append(tray)
            audit.extend(rng.sample(issued, rng.randrange(2, 6)))
        # A second station verifies a sample from the whole load.
        rng.shuffle(audit)
        batches.append(audit)
    return batches


def cases(seed):
    """Yield two ordinary lists of request lists in a fixed order."""
    rng = Random(seed)
    yield "m-transfer-windows", connection, _passengers(rng)
    yield "m-parcel-sort", sort_belt, _scans(rng)

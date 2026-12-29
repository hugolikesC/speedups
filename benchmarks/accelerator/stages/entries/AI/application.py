"""Choose a stock carton and a routing band for each packing ticket."""

from bisect import bisect_left as _lower_bound


# Nominal sides in millimetres, empty mass in grams and stock code.
_CARTONS = (
    (160, 110, 25, 35, b"C1"),
    (240, 170, 60, 80, b"C2"),
    (320, 230, 120, 180, b"C3"),
    (420, 300, 220, 360, b"C4"),
    (600, 400, 320, 680, b"C5"),
)
_BANDS = (250, 500, 1000, 2000, 3000, 5000, 7500, 10000, 15000, 20000)


def label():
    return "Cartons and shipping bands for packing tickets"


def _spec(seed, index):
    code = (seed * 2017 + index * 3253) % 8192
    size = code % 64
    service = ("GN", "GP", "AN", "AP")[(code // 64) % 4]
    load = 1 + code // 256
    a = 96 + 8 * size + seed % 7
    b = a * (52 + (7 * size + seed) % 21) // 100
    c = a * (10 + (11 * size + seed) % 36) // 100
    grams = 20 + load * (2 + a * b * c // 90000)
    x, y, z = ((a, b, c), (b, c, a), (c, a, b))[size % 3]
    return f"{service}{x:03d}x{y:03d}x{z:03d}/{grams:05d}"


def make(seed, n, k):
    if not n:
        return ()
    pool = tuple(_spec(seed, j) for j in range(k))
    return tuple(f"PK{seed:010d}-{i + 1:04d} {pool[i % k]}" for i in range(n))


def prepare(item):
    # Only the fixed-width parcel tag goes to the packing station.
    return item[-19:].encode("ascii")


def _fit(shape, padded):
    a, b, c = sorted((int(shape[2:5]), int(shape[6:9]), int(shape[10:13])), reverse=True)
    if padded:
        a, b, c = a + 20, b + 20, c + 20
    for box in _CARTONS:
        if a <= box[0] and b <= box[1] and c <= box[2]:
            return box
    return None


def _masses(service, box):
    a, b, c, tare, _ = box
    divisor = 4000 if service[:1] == b"A" else 6000
    if service[1:] == b"P":
        tare += 40
    return tare, (a * b * c + divisor - 1) // divisor


def finish(value):
    service = value[:2]
    box = _fit(value, service[1:] == b"P")
    if box is None:
        return b"MANUAL"
    tare, minimum = _masses(service, box)
    chargeable = max(int(value[14:]) + tare, minimum)
    i = _lower_bound(_BANDS, chargeable)
    if i == len(_BANDS):
        return b"MANUAL"
    return b"%s-%s-%dg" % (service, box[4], _BANDS[i])


def _plan(service, box):
    limits = []
    labels = []
    if box is not None:
        tare, minimum = _masses(service, box)
        # Move the mass limit back to unpacked grams, keeping ties inclusive.
        for band in _BANDS:
            if band >= minimum and band >= tare:
                limits.append(f"{band - tare:05d}")
                labels.append(b"%s-%s-%dg" % (service, box[4], band))
    labels.append(b"MANUAL")
    return limits, labels


def fast(items):
    shapes = {}
    plans = {}
    answers = []
    for item in items:
        # The service, wrapping and three sides determine the whole band table.
        shape = item[-19:-6]
        plan = shapes.get(shape)
        if plan is None:
            service = shape[:2].encode("ascii")
            box = _fit(shape, service[1:] == b"P")
            key = service, box
            plan = plans.get(key)
            if plan is None:
                plan = plans[key] = _plan(service, box)
            shapes[shape] = plan
        limits, labels = plan
        answers.append(labels[_lower_bound(limits, item[-5:])])
    return tuple(answers)

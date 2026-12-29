"""Route packed parcels and print half-kilogram shipping bands."""


def label():
    return "Parcel handling lanes and shipping weight bands"


def make(seed, n, k):
    if not n:
        return ()
    profiles = []
    for r in range(k):
        # A stock carton can carry many different loads.
        shape = (19 * r + seed) % 64
        a = 24 + 9 * (shape // 8)
        b = 16 + 10 * ((shape // 2) % 4)
        c = 10 + 16 * (shape % 2)
        load = (37 * (r // 64) + 13 * shape + 23 * seed) % 128
        grams = 120 + a * b * c * (50 + 2 * load) // 1000
        profiles.append(b"%02dx%02dx%02d/%05d" % (a, b, c, grams))

    first = (seed - 1) * 8192 + 1
    return tuple(profiles[i % k] + b" P%013d" % (first + i) for i in range(n))


def prepare(item):
    """Extract the printable packing specification without its parcel number."""
    return item[:14].decode("ascii")


def _carton(spec):
    a, b, c = int(spec[:2]), int(spec[3:5]), int(spec[6:8])
    length = max(a, b, c)
    span = 2 * (a + b + c) - length
    if length <= 45 and span <= 130:
        lane = "BIN"
    elif length <= 75 and span <= 200:
        lane = "BELT"
    else:
        lane = "CART"
    return lane, (a * b * c + 2499) // 2500


def finish(value):
    lane, minimum = _carton(value)
    gross = int(value[9:])
    units = max(minimum, (gross + 499) // 500)
    return f"{lane}-{units:03d}"


def fast(items):
    cartons = {}
    lanes = {}
    result = []
    for item in items:
        box = item[:9]
        rule = cartons.get(box)
        if rule is None:
            lane, minimum = _carton(box)
            # Equal masses put the space before the parcel ID below the tilde.
            cutoff = box + b"%05d~" % min(99999, 500 * minimum)
            tags = lanes.setdefault(lane, {})
            base = tags.get(minimum)
            if base is None:
                base = tags[minimum] = f"{lane}-{minimum:03d}"
            rule = cartons[box] = (cutoff, base, lane, tags)
        cutoff, tag, lane, tags = rule
        if item > cutoff:
            units = (int(item[9:14]) + 499) // 500
            tag = tags.get(units)
            if tag is None:
                tag = tags[units] = f"{lane}-{units:03d}"
        result.append(tag)
    return tuple(result)

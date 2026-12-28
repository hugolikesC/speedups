"""Apply one ordered list of source positions to multiple packed byte sequences."""

from operator import itemgetter


def _index(order, fields):
    return tuple(bytes(map(field.__getitem__, order)) for field in fields)


def _compiled(order, fields):
    # itemgetter returns a scalar for one argument and requires at least one.
    if len(order) < 2:
        return _index(order, fields)
    get = itemgetter(*order)
    return tuple(map(bytes, map(get, fields)))


def _windows(order, width):
    # [lo, hi] is the intersection of legal window starts for this prefix.
    # A source position x allows any start from x-255 through x.
    groups = []
    first = lo = 0
    hi = width - 256
    for i, x in enumerate(order):
        if x < lo or x > hi + 255:
            if i - first < 16:
                return None  # a short nonfinal fragment
            groups.append((first, i, hi))
            first, lo, hi = i, 0, width - 256
        if x < hi:
            hi = x
        if x > lo + 255:
            lo = x - 255
    groups.append((first, len(order), hi))
    return groups


def gather(order, fields):
    """Gather valid nonnegative positions from a tuple of equal-length bytes."""
    if len(fields) < 4 or len(order) < 16:
        return _compiled(order, fields)
    width = len(fields[0])
    if width <= 256:
        take = bytes(order).translate
        if width == 256:
            return tuple(map(take, fields))
        return tuple(take(field.ljust(256)) for field in fields)

    groups = _windows(order, width)
    if groups is None:
        return _compiled(order, fields)
    parts = []
    for first, end, base in groups:
        offsets = bytes(pos - base for pos in order[first:end])
        parts.append((slice(base, base + 256), offsets.translate))
    if len(parts) == 1:
        block, take = parts[0]
        return tuple(take(field[block]) for field in fields)
    return tuple(b"".join([take(field[block]) for block, take in parts])
                 for field in fields)


def _job(payload, project):
    kind, spec, fields = payload
    if kind == "resize":
        # Centre of each output pixel mapped to its input cell.
        if not spec or not fields:
            return project((), fields)
        width = len(fields[0])
        stride, den = 2 * width, 2 * spec
        order = tuple(x // den for x in range(width, width + stride * spec, stride))
        return project(order, fields)
    if kind == "finish":
        order = tuple(sorted(range(len(spec)), key=spec.__getitem__))
        return order, tuple(map(spec.__getitem__, order)), project(order, fields)
    if kind == "calendar":
        weekday, closed = spec
        order = tuple(i for i, shut in enumerate(closed) if not shut and (weekday+i) % 7 < 5)
        return order, project(order, fields)
    if kind == "picklist":
        # Each requested stock code is a row number. Duplicate orders matter.
        return project(spec, fields)
    raise ValueError("unknown operation")


def direct(payload):
    return _job(payload, _index)


def strong(payload):
    return _job(payload, _compiled)


def optimized(payload):
    return _job(payload, gather)


def label():
    return ("Resize grayscale scan lines by nearest neighbour",
            "Rank vehicle checkpoint data by finish time with stable ties",
            "Export machine schedules for open weekdays",
            "Look up warehouse attributes in pick list order")


def cases(seed):
    from random import Random
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def packed(size, count):
        return tuple(bytes(draw(256) for _ in range(size)) for _ in range(count))

    width, height = 500 + draw(80), 64 + draw(8)
    target = 740 + draw(160)
    raster = tuple(bytes((3*x + 5*y + draw(24)) % 256 for x in range(width))
                   for y in range(height))

    vehicles = 180 + draw(45)
    times = tuple(36000 + draw(480) for _ in range(vehicles))
    throttle = packed(vehicles, 128)

    days = 1461
    calendar = (draw(7), bytes(draw(20) == 0 for _ in range(days)))
    machines = tuple(bytes(b"ABCD- "[draw(6)] for _ in range(days)) for _ in range(48))

    products = 4096
    requests = tuple(draw(products) for _ in range(3000))
    attributes = packed(products, 8)
    return {
        "first": ("resize", target, raster),
        "second": ("finish", times, throttle),
        "third": ("calendar", calendar, machines),
        "adverse": ("picklist", requests, attributes),
    }

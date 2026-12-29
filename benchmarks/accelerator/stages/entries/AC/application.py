"""Print zone, packaging and weight bands for a parcel manifest."""

_CARTONS = ("Flat mailer", "Book box", "Standard box", "Large box")
_MIN_HALVES = (1, 2, 5, 9)


def label():
    return "Parcel dispatch labels with packaging and weight bands"


def make(seed, n, k):
    """Build fixed-width manifest rows with distinct consignment references."""
    offset = seed * 7919
    batch = offset % 10_000_000_000
    rows = []
    for i in range(n):
        # Enumerate the 32 zone/carton combinations and 9600 scale readings.
        index = (offset + 10007 * (i % k)) % (32 * 9600)
        mass_offset, route = divmod(index, 32)
        zone_offset, carton = divmod(route, 4)
        profile = f"{zone_offset + 1}{carton}{400 + mass_offset:04d}"
        rows.append(f"{profile} P{batch:010d}-{i + 1:04d}")
    return tuple(rows)


def prepare(item):
    """Extract the numeric sort key, dropping the consignment reference."""
    return int(item[:6])


def finish(value):
    route, grams = divmod(value, 10000)
    zone, carton = divmod(route, 10)
    halves = max(_MIN_HALVES[carton], (grams + 499) // 500)
    return f"Zone {zone} / {_CARTONS[carton]} / {halves // 2}.{5 * (halves % 2)} kg band"


def fast(items):
    """Share labels for equal routes and equal rounded scale readings."""
    labels = {}
    lookup = labels.get
    result = []
    append = result.append
    for item in items:
        # Each route occupies 20 consecutive half-kilogram slots.
        slot = (int(item[:6]) - 1) // 500
        text = lookup(slot)
        if text is None:
            carton = int(item[1])
            halves = max(_MIN_HALVES[carton], slot % 20 + 1)
            text = (f"Zone {item[0]} / {_CARTONS[carton]} / "
                    f"{halves // 2}.{5 * (halves % 2)} kg band")
            labels[slot] = text
        append(text)
    return tuple(result)

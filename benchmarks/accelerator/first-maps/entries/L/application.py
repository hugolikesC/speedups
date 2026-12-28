"""Convert carton labels to light positions on a packing shelf."""


def label():
    return "Packing box labels to shelf light positions"


def unique(seed, n):
    """Issue a disjoint block of carton numbers and cycle through the bays."""
    first = (seed - 1) * 8192 + 1
    labels = []
    for i in range(n):
        row = 65 + (seed - 1 + i // 8) % 26
        bay = 1 + (seed - 1 + i) % 8
        labels.append(b"%013d-%c%d" % (first + i, row, bay))
    return tuple(labels)


def convert(item):
    """Return the zero-based light for a row A to Z and a bay 1 to 8."""
    return (item[-2] - 65) * 8 + (item[-1] - 49)


def fast(items):
    count = len(items)
    if count < 32:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == count:
        return (convert(items[0]),) * count

    # Treat the two columns as base-256 integers, one digit per carton.
    records = b"".join(items)
    rows = int.from_bytes(records[14::16], "little")
    bays = int.from_bytes(records[15::16], "little")
    units = int.from_bytes(b"\x01" * count, "little")
    lights = 8 * rows + bays - (8 * 65 + 49) * units
    return tuple(lights.to_bytes(count, "little"))

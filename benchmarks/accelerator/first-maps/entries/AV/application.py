"""Convert warehouse count labels to product catalog import rows."""


def label():
    return "Warehouse stock counts to catalog import rows"


def unique(seed, n):
    families = (b"bin", b"Box", b"Crate", b"tray")
    colors = (b"Gy", b"bk", b"Rd", b"wh", b"BL")
    rows = []
    for offset in range(n):
        serial = (97 * seed + offset) % 1_000_000
        family = families[serial % len(families)]
        color = colors[(serial // len(families)) % len(colors)]
        quantity = (31 * serial + seed) % 1201
        rows.append(b"%s-%06d-%s:%d" % (family, serial, color, quantity))
    return tuple(rows)


def convert(item):
    return item.replace(b"-", b"").replace(b":", b",").upper()


def fast(items):
    n = len(items)
    if n < 4:
        return tuple(map(convert, items))
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (convert(items[0]),) * n

    # Only build a row index when the prefix suggests substantial repetition.
    repeated = n >= 128 and len(set(items[:32])) <= 16
    rows = dict.fromkeys(items) if repeated else items
    table = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz:",
                            b"ABCDEFGHIJKLMNOPQRSTUVWXYZ,")
    batch = b"\n".join(rows).translate(table, b"-")
    converted = batch.split(b"\n")
    if repeated:
        lookup = dict(zip(rows, converted))
        return tuple(map(lookup.__getitem__, items))
    return tuple(converted)

"""Format ASCII timetable exports for a 24-cell departure display."""


def label():
    return "Transit departure signs for 24-character displays"


def unique(seed, n):
    roots = (b"Ash", b"Birch", b"Cedar", b"Elm", b"Fir", b"Maple", b"Oak", b"Pine",
             b"Poplar", b"Spruce", b"Willow", b"Beech", b"Linden", b"Alder",
             b"Hazel", b"Larch")
    kinds = (b"Station", b"Square", b"Gate", b"Park", b"Wharf", b"Pier", b"Grove",
             b"Depot", b"Hill", b"Bay", b"Beach", b"Point", b"Hall", b"Court",
             b"Mill", b"Plaza")
    layout, phase = divmod(seed - 1, 8)
    layout, bay_shift = divmod(layout, 64)
    start, name_shift = divmod(layout, 256)
    rows = []
    for i in range(n):
        slot, line = divmod((start + i) % 8192, 64)
        service = (line + phase) % 64
        hour, minute = divmod(270 + 9 * slot + service % 8, 60)
        root, kind = divmod((17 * service + name_shift) % 256, 16)
        bank, bay = divmod((service + bay_shift) % 64, 8)
        rows.append(b"%02d.%02d;%02d;%s_%s;%c%d" %
                    (hour, minute, line + 1, roots[root], kinds[kind], 65 + bank, bay + 1))
    return tuple(rows)


def convert(item):
    row = item.upper().replace(b".", b":")
    row = row.replace(b";", b" ").replace(b"_", b" ")
    return row.replace(b" STATION ", b" STN ").replace(b" SQUARE ", b" SQ ")


def fast(items):
    if not items:
        return ()
    n = len(items)
    first = items[0]
    if n == 1 or (first == items[-1] and items.count(first) == n):
        return (convert(first),) * n

    # A sample controls only whether to pay for a full dictionary.
    repeated = n >= 64 and len(set(items[:32] + items[-32:])) <= 32
    rows = tuple(dict.fromkeys(items)) if repeated else items
    table = bytes.maketrans(b".;_abcdefghijklmnopqrstuvwxyz",
                            b":  ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    block = b"\0".join(rows).translate(table)
    block = block.replace(b" STATION ", b" STN ").replace(b" SQUARE ", b" SQ ")
    signs = block.split(b"\0")
    if repeated:
        by_row = dict(zip(rows, signs))
        return tuple(map(by_row.__getitem__, items))
    return tuple(signs)

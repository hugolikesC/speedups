"""Print a capacity and carton orientation for each shelf address."""

from itertools import permutations


_TURNS = (b"LWH", b"LHW", b"WLH", b"WHL", b"HLW", b"HWL")


def label():
    return "Shelf labels for uniform carton packing"


def unique(seed, n):
    # A site has 32 aisles, 64 bays per aisle and four shelf levels.
    site, start = divmod(seed - 1, 8192)
    layout, stock = divmod(site, 128)
    depth_step, width_step = divmod(layout, 32)
    rows = []
    for i in range(n):
        aisle, offset = divmod((start + i) % 8192, 256)
        bay, level = divmod(offset, 4)
        span = 900 + 200 * (aisle // 8) + 5 * width_step
        depth = 400 + 200 * (bay // 32) + 5 * depth_step
        height = (640, 490, 380, 300)[level]

        # The same standard carton sizes are stocked at many locations.
        size = (stock + start + 17 * aisle + 7 * bay + 31 * level) % 128
        length = 240 + 40 * (size % 8)
        width = 150 + 60 * (size // 8 % 4)
        tall = 120 + 80 * (size // 32)
        rows.append(b"A%02d-B%02d-L%d %dx%dx%d %dx%dx%d" % (
            aisle + 1, bay + 1, level + 1, span, depth, height,
            length, width, tall))
    return tuple(rows)


def convert(item):
    address, shelf, carton = item.split()
    span, depth, height = map(int, shelf.split(b"x"))
    sides = map(int, carton.split(b"x"))
    best = 0
    for turn, (x, y, z) in zip(_TURNS, permutations(sides)):
        count = (span // x) * (depth // y) * (height // z)
        if count > best:
            best, orientation = count, turn
    if not best:
        return address + b" HOLD"
    return b"%s %d %s" % (address, best, orientation)


def fast(items):
    labels = dict.fromkeys(items)
    dimensions = {}
    plans = {}
    for item in labels:
        address, _, spec = item.partition(b" ")
        tail = plans.get(spec)
        if tail is None:
            shelf, carton = spec.split()
            rack = dimensions.get(shelf)
            if rack is None:
                rack = dimensions[shelf] = tuple(map(int, shelf.split(b"x")))
            box = dimensions.get(carton)
            if box is None:
                box = dimensions[carton] = tuple(map(int, carton.split(b"x")))

            # Rows are shelf axes. Columns are carton length, width and height.
            x, y, z = rack
            a, b, c = box
            xa, xb, xc = x // a, x // b, x // c
            ya, yb, yc = y // a, y // b, y // c
            za, zb, zc = z // a, z // b, z // c
            counts = (xa * yb * zc, xa * yc * zb, xb * ya * zc,
                      xb * yc * za, xc * ya * zb, xc * yb * za)
            best = max(counts)
            if best:
                tail = b" %d %s" % (best, _TURNS[counts.index(best)])
            else:
                tail = b" HOLD"
            plans[spec] = tail
        labels[item] = address + tail

    if len(labels) == len(items):
        return tuple(labels.values())
    return tuple(map(labels.__getitem__, items))

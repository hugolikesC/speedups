"""Route fine pixel selections to quadtree tiles in a raster atlas."""


def label():
    return "Quadtree labels for raster atlas selections"


def make(seed, n, k):
    # Scan the same pixel offset across the selected tiles before advancing.
    top, left = divmod(seed - 1, 32768)
    top += 16384
    left += 16384
    items = []
    for i in range(n):
        visit, tile = divmod(i, k)
        down, across = divmod(tile, 128)
        row, col = top + down, left + across
        y, x = divmod((seed + visit) % 65536, 256)
        items.append(f"{row:04X}{col:04X}@{y:03d},{x:03d}")
    return tuple(items)


def prepare(item):
    # The tile store uses the eight ASCII digits before the pixel offset.
    return item[:8].encode("ascii")


def finish(value):
    row, col = divmod(int(value, 16), 65536)
    path = []
    for level in range(15, -1, -1):
        south = (row >> level) & 1
        east = (col >> level) & 1
        path.append("0123"[2 * south + east])
    return "".join(path)


def fast(items):
    paths = {}
    labels = []
    for item in items:
        address = item[:8]
        path = paths.get(address)
        if path is None:
            # Reading binary digits as hex spaces the original bits four
            # places apart. The row starts at bit 64 and the column at 0.
            spaced = int(f"{int(address, 16):b}", 16)
            # Put each row bit one place above its corresponding column bit.
            digits = (spaced | (spaced >> 63)) & 0xFFFFFFFFFFFFFFFF
            path = paths[address] = f"{digits:016x}"
        labels.append(path)
    return tuple(labels)

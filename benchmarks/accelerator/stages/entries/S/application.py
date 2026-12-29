"""Find the printed atlas page and grid cell for a raster pixel."""


def label():
    return "Atlas page and cell from a Morton pixel address"


def make(seed, n, k):
    if not n:
        return ()
    offset, first = divmod(seed - 1, 65536)
    points = []
    for i in range(n):
        cell = (first + 693 * (i % k)) % 65536
        within = (offset + 73 * i) % 16384
        points.append((cell << 14) | within)
    return tuple(points)


def prepare(item):
    # Drop seven low bits of each interleaved coordinate.
    return item >> 14


def _even_bits(word):
    # Compact alternate bits into adjacent pairs, then fours, then a byte.
    word &= 0x5555
    word = (word | word >> 1) & 0x3333
    word = (word | word >> 2) & 0x0F0F
    return (word | word >> 4) & 0xFF


def finish(value):
    east = _even_bits(value)
    north = _even_bits(value >> 1)
    page_col, col = divmod(east, 16)
    page_row, row = divmod(255 - north, 16)
    page = 16 * page_row + page_col + 1
    return page * 10000 + (row + 1) * 100 + col + 1


def _parts(origin, east, north):
    # Each new address bit doubles the table. Its upper half includes
    # the displacement for that bit, leaving the lower half unchanged.
    entries = [origin]
    for _ in range(4):
        entries += [v + east for v in entries]
        entries += [v + north for v in entries]
        east *= 2
        north *= 2
    return entries


def fast(items):
    if not items:
        return ()
    first = items[0] >> 14
    # The extrema certify a single cell even if the pixels are shuffled.
    if (items[-1] >> 14) == first and (min(items) >> 14) == (max(items) >> 14):
        return (finish(first),) * len(items)

    # High byte of the cell address selects the page. The low byte
    # selects a row and column within that page. North runs up the map.
    pages = _parts((15 * 16 + 1) * 10000, 10000, -16 * 10000)
    cells = _parts(16 * 100 + 1, 1, -100)
    codes = [pages[p >> 22] + cells[(p >> 14) & 255] for p in items]
    return tuple(codes)

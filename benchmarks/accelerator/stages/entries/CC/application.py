"""Link points in a tiled drawing to a spreadsheet checklist."""


def label():
    return "Spreadsheet labels for drawing tiles"


def make(seed, n, k):
    points = []
    sheet, start = divmod(seed, 10000)
    for i in range(n):
        visit, slot = divmod(i, k)
        tile = (7919 * start + 137 * slot) % 10000
        offset = (sheet + 4099 * tile + 7001 * visit) % 1000000
        east, north = divmod(tile, 100)
        dx, dy = divmod(offset, 1000)
        points.append(b"%02d,%02d/%03d,%03d" % (east, north, dx, dy))
    return tuple(points)


def prepare(item):
    """Drop the offsets within the tile, keeping the east and north indices."""
    return item[:5]


def _column(east):
    if east < 26:
        return bytes((65 + east,))
    high, low = divmod(east, 26)
    return bytes((64 + high, 65 + low))


def finish(value):
    """Turn a southwest-origin tile coordinate into a spreadsheet address."""
    east = int(value[:2])
    north = int(value[3:])
    return _column(east) + (b"%d" % (100 - north))


def fast(items):
    cells = {}
    columns = [None] * 100
    rows = [None] * 100
    result = []
    for point in items:
        tile = point[:5]
        address = cells.get(tile)
        if address is None:
            # ASCII '0' is 48, so the two digit offsets total 10 * 48 + 48.
            east = 10 * tile[0] + tile[1] - 528
            north = 10 * tile[3] + tile[4] - 528
            column = columns[east]
            if column is None:
                columns[east] = column = _column(east)
            row = rows[north]
            if row is None:
                rows[north] = row = b"%d" % (100 - north)
            cells[tile] = address = column + row
        result.append(address)
    return tuple(result)

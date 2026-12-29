"""Label pixel samples by the worksheet cell of their image tile."""


def label():
    return "Spreadsheet cells for image tile samples"


def make(seed, n, k):
    # The low part selects the first tile, the high part its first pixel.
    pixel_start, tile_start = divmod(seed - 1, 512 * 512)
    samples = []
    for i in range(n):
        tile = (tile_start + 997 * (i % k)) % (512 * 512)
        pixel = (pixel_start + 257 * i) % (256 * 256)
        row, col = divmod(tile, 512)
        y, x = divmod(pixel, 256)
        samples.append(b"%03d,%03d/%03d,%03d" % (col + 1, row + 1, x, y))
    return tuple(samples)


def prepare(item):
    return item[:7].decode("ascii")


def _column(number):
    prefix, last = divmod(int(number) - 1, 26)
    letter = chr(65 + last)
    return chr(64 + prefix) + letter if prefix else letter


def finish(value):
    return _column(value[:3]) + value[4:].lstrip("0")


def fast(items):
    cells = {}
    columns = {}
    rows = {}
    labels = []
    for item in items:
        cell = item[:7]
        name = cells.get(cell)
        if name is None:
            c = cell[:3]
            r = cell[4:]
            column = columns.get(c)
            if column is None:
                column = columns[c] = _column(c)
            row = rows.get(r)
            if row is None:
                row = rows[r] = r.lstrip(b"0").decode("ascii")
            name = cells[cell] = column + row
        labels.append(name)
    return tuple(labels)

"""Map pixel requests on a tiled drawing canvas to Morton cell numbers."""


def label():
    return 'Canvas pixel requests to Morton grid cells'


def make(seed, n, k):
    """Sweep a patch of tiles, visiting the next local pixel on each pass."""
    left = (seed - 1) % (65536 - 127)
    top = (257 * (seed - 1)) % (65536 - 63)
    records = []
    for i in range(n):
        sweep, position = divmod(i, k)
        row, column = divmod(position, 128)
        v, u = divmod((seed - 1 + sweep) % 65536, 256)
        records.append(f'{left + column:05d},{top + row:05d}/{u:03d},{v:03d}')
    return tuple(records)


def prepare(item):
    """Extract the fixed-width cell address, dropping the local pixel."""
    return item[:11]


def _spread(field):
    # Reading binary digits in base four places each bit in an even position.
    return int(f'{int(field):b}', 4)


def finish(value):
    """Interleave the bits of the column and row, column first from bit zero."""
    return _spread(value[:5]) | (_spread(value[6:]) << 1)


def fast(items):
    """Share full cell numbers and also the contributions of each axis."""
    cells = {}
    columns = {}
    rows = {}
    output = []
    for item in items:
        cell = item[:11]
        number = cells.get(cell)
        if number is None:
            x = cell[:5]
            y = cell[6:]
            even = columns.get(x)
            if even is None:
                even = columns[x] = _spread(x)
            odd = rows.get(y)
            if odd is None:
                odd = rows[y] = _spread(y) << 1
            number = cells[cell] = even | odd
        output.append(number)
    return tuple(output)

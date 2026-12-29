"""Turn millimetre coordinates on an exhibit plan into grid references."""


def label():
    return "Exhibit floor grid references from plan coordinates"


def make(seed, n, k):
    offset, first = divmod(seed, 10000)
    points = []
    for i in range(n):
        section = (first + 101 * (i % k)) % 10000
        row, column = divmod(section, 100)
        dy, dx = divmod((offset + 7919 * i) % 1000000, 1000)
        points.append(b"%05d,%05d" % (1000 * column + dx, 1000 * row + dy))
    return tuple(points)


def prepare(item):
    # Each five-digit coordinate starts with two whole-metre digits.
    return int(item[6:8] + item[:2])


def _column(index):
    group, letter = divmod(index, 26)
    last = chr(65 + letter)
    return chr(64 + group) + last if group else last


def finish(value):
    row, column = divmod(value, 100)
    return _column(column) + str(row + 1)


def fast(items):
    columns = {}
    rows = {}
    references = []
    for point in items:
        x = point[:2]
        y = point[6:8]
        letters = columns.get(x)
        if letters is None:
            letters = columns[x] = _column(int(x))
        number = rows.get(y)
        if number is None:
            number = rows[y] = str(int(y) + 1)
        references.append(letters + number)
    return tuple(references)

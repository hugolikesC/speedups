"""Label drawing sections for points on a local survey grid."""


def label():
    return "Drawing section labels from survey coordinates"


def make(seed, n, k):
    """Generate distinct points at centimetre precision in k grid squares."""
    offset, start = divmod(seed - 1, 10000)
    points = []
    for i in range(n):
        visit, group = divmod(i, k)
        # Both strides are coprime to their respective decimal grid sizes.
        section = (start + 2437 * group) % 10000
        east, north = divmod(section, 100)
        position = (offset + 13579321 * group + 61803397 * visit) % 100000000
        dx, dy = divmod(position, 10000)
        x = 10000 * east + dx
        y = 10000 * north + dy
        points.append(f"{x // 100:04d}.{x % 100:02d},{y // 100:04d}.{y % 100:02d}")
    return tuple(points)


def prepare(item):
    """Combine the first two digits of each coordinate into a section ID."""
    return int(item[:2] + item[8:10])


def finish(value):
    """Format the half-open extent of a 100 m square in metres."""
    column, row = divmod(value, 100)
    west = 100 * column
    south = 100 * row
    return f"E [{west}, {west + 100}) m / N [{south}, {south + 100}) m"


def fast(items):
    columns = {}
    rows = {}
    labels = []
    for item in items:
        x = item[:2]
        y = item[8:10]
        column = columns.get(x)
        if column is None:
            west = int(x) * 100
            column = columns[x] = (f"E [{west}, {west + 100}) m / ", {})
        prefix, squares = column
        text = squares.get(y)
        if text is None:
            suffix = rows.get(y)
            if suffix is None:
                south = int(y) * 100
                suffix = rows[y] = f"N [{south}, {south + 100}) m"
            text = squares[y] = prefix + suffix
        labels.append(text)
    return tuple(labels)

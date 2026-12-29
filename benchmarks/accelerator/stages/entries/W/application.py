"""Export SVG polygon points for the map section assigned to each marker."""


def label():
    return "Hexagonal map section outlines for SVG markers"


def make(seed, n, k):
    items = []
    for i in range(n):
        # Visit distinct addresses on the 100 by 100 map before wrapping.
        address = (97 * seed + 137 * (i % k)) % 10000
        column, row = divmod(address, 100)
        marker = 8192 * seed + i
        items.append(f"{column:02d}/{row:02d}|P{marker:013d}")
    return tuple(items)


def prepare(item):
    return item[:5]


def finish(value):
    column = int(value[:2])
    row = int(value[3:])
    x = 21 * column
    y = 24 * row + 12 * (column % 2)
    x1, x2 = x + 7, x + 21
    middle, bottom = y + 12, y + 24
    return (f"{x},{middle} {x1},{y} {x2},{y} "
            f"{x + 28},{middle} {x2},{bottom} {x1},{bottom}")


def fast(items):
    outlines = {}
    columns = {}
    rows = ({}, {})
    result = []
    for item in items:
        section = item[:5]
        points = outlines.get(section)
        if points is None:
            col = section[:2]
            horizontal = columns.get(col)
            if horizontal is None:
                column = int(col)
                x = 21 * column
                # Include the separator before each point except the first.
                horizontal = (f"{x},", f" {x + 7},", f" {x + 21},",
                              f" {x + 28},", column % 2)
                columns[col] = horizontal
            x0, x1, x2, x3, parity = horizontal

            row = section[3:]
            row_cache = rows[parity]
            vertical = row_cache.get(row)
            if vertical is None:
                y = 24 * int(row) + 12 * parity
                vertical = (str(y), str(y + 12), str(y + 24))
                row_cache[row] = vertical
            top, mid, base = vertical
            points = (f"{x0}{mid}{x1}{top}{x2}{top}"
                      f"{x3}{mid}{x2}{base}{x1}{base}")
            outlines[section] = points
        result.append(points)
    return tuple(result)

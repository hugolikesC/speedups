"""Check generation and invert the atlas layout to cover every grid cell."""

import application as app


def require(ok, what):
    if not ok:
        raise AssertionError(what)


def compare(items, expected=None):
    direct = tuple(map(app.finish, map(app.prepare, items)))
    actual = app.fast(items)
    require(type(actual) is tuple and actual == direct, "full ordered result")
    for result in (direct, actual):
        require(all(type(v) is int and 0 <= v <= 10**15 for v in result), "output type")
    if expected is not None:
        require(actual == expected, "independent atlas reference")


def hand():
    # Southwest, southeast, northwest, northeast, then interior cells.
    words = (0x0000, 0x5555, 0xAAAA, 0xFFFF, 0xA3A6, 0xAA55, 0xA9AA)
    wanted = (2411601, 2561616, 10101, 160116, 340303, 11616, 180101)
    starts = tuple(word << 14 for word in words)
    ends = tuple(start + 16383 for start in starts)
    require(tuple(map(app.prepare, starts)) == tuple(map(app.prepare, ends)) == words,
            "cell boundaries")
    compare((), ())
    compare(starts + ends, wanted * 2)
    compare((starts[4], ends[4], starts[4]), (340303,) * 3)
    compare((ends[0], starts[2], starts[0]), (2411601, 10101, 2411601))


def every_cell():
    # Start at the printed page, row and column. Interleave bits directly
    # to create test inputs independently of the two decoding algorithms.
    axis = tuple(sum(1 << (2 * i) for i in range(8) if x & (1 << i))
                 for x in range(256))
    for start in range(0, 256, 32):
        items, wanted = [], []
        for page in range(start, start + 32):
            for row in range(16):
                north = 255 - (page // 16 * 16 + row)
                for col in range(16):
                    east = page % 16 * 16 + col
                    word = axis[east] | (axis[north] << 1)
                    items.append((word << 14) | (16 * row + col))
                    wanted.append((page + 1) * 10000 + 100 * (row + 1) + col + 1)
        compare(tuple(items), tuple(wanted))


def generated(seed):
    reference = tuple(map(app.prepare, app.make(seed, 8192, 8192)))
    for n, k in ((0, 0), (1, 1), (32, 1), (37, 6), (129, 17),
                 (8192, 1), (8192, 127), (8192, 8192)):
        items = app.make(seed, n, k)
        require(type(items) is tuple and len(items) == n, "input length")
        require(all(type(x) is int and 0 <= x < 2**30 for x in items), "input type")
        require(len(set(items)) == n, "distinct pixels")
        require(items == app.make(seed, n, k), "determinism")
        cells = tuple(map(app.prepare, items))
        require(all(type(c) is int and 0 <= c < 65536 for c in cells), "cell type")
        require(len(set(cells)) == k, "distinct cells")
        require(cells == tuple(reference[i % k] for i in range(n)), "residue property")
        compare(items)
        compare(items[1::2] + items[::2])
    return app.make(seed, 173, 29)


def main():
    name = app.label()
    require(type(name) is str and 1 <= len(name) <= 60 and name.isascii()
            and name.isprintable() and "|" not in name, "label")
    hand()
    every_cell()
    a, b = generated(1), generated(2)
    require(a != b, "seed variation")
    compare(a[::-1] + b + a[::3] * 2 + b[::-1])
    compare((a[0],) * 127)
    print("PASS")


if __name__ == "__main__":
    main()

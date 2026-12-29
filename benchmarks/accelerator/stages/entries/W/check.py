"""Compare the export with coordinates constructed from hexagon centers."""

import re

import application


def text(value):
    return (type(value) is str and 1 <= len(value) <= 120
            and value.isascii() and value.isprintable())


def centered(col, row):
    cx = 14 + 21 * col
    cy = 24 * row + (24 if col & 1 else 12)
    offsets = ((-14, 0), (-7, -12), (7, -12), (14, 0), (7, 12), (-7, 12))
    return " ".join(f"{cx + dx},{cy + dy}" for dx, dy in offsets)


def batch(items, expected):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    fast = application.fast(items)
    for result in (direct, fast):
        assert type(result) is tuple and result == expected
        assert all(text(points) for points in result)


def hand_examples():
    items = ("00/00|P0000000000001", "01/00|P0000000000002",
             "02/01|P0000000000003", "99/99|P0000000000004",
             "00/00|P0000000000005")
    first = "0,12 7,0 21,0 28,12 21,24 7,24"
    answers = (first, "21,24 28,12 42,12 49,24 42,36 28,36",
               "42,36 49,24 63,24 70,36 63,48 49,48",
               "2079,2400 2086,2388 2100,2388 2107,2400 2100,2412 2086,2412",
               first)
    assert application.prepare(items[1]) == "01/00"
    batch(items, answers)
    batch(items[::-1] * 4, answers[::-1] * 4)
    batch((), ())


def generated(seed, n, k, canonical, geometry):
    items = application.make(seed, n, k)
    assert type(items) is tuple and items == application.make(seed, n, k)
    assert len(items) == len(set(items)) == n
    assert all(text(item) and re.fullmatch(r"[0-9]{2}/[0-9]{2}\|P[0-9]{13}", item)
               for item in items)
    codes = tuple(map(application.prepare, items))
    assert len(set(codes)) == k and all(text(code) for code in codes)
    for i, code in enumerate(codes):
        assert code == canonical[i % k] == items[i].partition("|")[0]
    expected = tuple(geometry[code] for code in codes)
    batch(items, expected)
    batch(items[1::2] + items[::2], expected[1::2] + expected[::2])


def main():
    title = application.label()
    assert text(title) and len(title) <= 60 and "|" not in title
    hand_examples()
    geometry = {f"{c:02d}/{r:02d}": centered(c, r)
                for c in range(100) for r in range(100)}
    full = []
    for seed in (1, 2):
        items = application.make(seed, 8192, 8192)
        canonical = tuple(item.partition("|")[0] for item in items)
        for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 256),
                     (8192, 127), (8192, 1), (8192, 8192)):
            generated(seed, n, k, canonical, geometry)
        full.append(items)
    first, second = full
    assert set(first).isdisjoint(second)
    mixed = first[::2] + second[::-1] + first[1::2] + second[:32] * 3
    codes = tuple(item.partition("|")[0] for item in mixed)
    assert set(codes) == geometry.keys()
    batch(mixed, tuple(geometry[code] for code in codes))


if __name__ == "__main__":
    main()

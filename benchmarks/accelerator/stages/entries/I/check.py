"""Deterministic checks for bin records and both label implementations."""
from fractions import Fraction

import application


def printable(value):
    assert type(value) is bytes and 1 <= len(value) <= 120
    assert 32 <= min(value) and max(value) <= 126


def reference(size):
    w, d, h = map(int, size.split(b"x"))

    def inch(mm):
        nearest = round(Fraction(mm * 16, 1) / Fraction("25.4"))
        length = Fraction(nearest, 16)
        whole = int(length)
        if whole and length > whole:
            return f"{whole} {length - whole}"
        return str(length)

    tenths, rest = divmod(w * d * h, 100000)
    if rest >= 50000:
        tenths += 1
    return (f"{w}x{d}x{h} mm / {inch(w)} x {inch(d)} x {inch(h)} in / "
            f"{tenths // 10}.{tenths % 10} L").encode("ascii")


def compare(rows, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, rows)))
    batch = application.fast(rows)
    assert type(batch) is tuple and len(batch) == len(rows)
    for a, b in zip(direct, batch):
        printable(a)
        printable(b)
        assert a == b
    if expected is not None:
        assert batch == expected


def hand():
    sizes = (b"300x200x100", b"508x381x254", b"25x50x40", b"5x10x20")
    answers = (
        b"300x200x100 mm / 11 13/16 x 7 7/8 x 3 15/16 in / 6.0 L",
        b"508x381x254 mm / 20 x 15 x 10 in / 49.2 L",
        b"25x50x40 mm / 1 x 1 15/16 x 1 9/16 in / 0.1 L",
        b"5x10x20 mm / 3/16 x 3/8 x 13/16 in / 0.0 L",
    )
    rows = tuple(b"%014d %s" % (i + 1, s) for i, s in enumerate(sizes))
    assert tuple(map(application.prepare, rows)) == sizes
    compare(rows, answers)
    compare(rows[::-1] * 3, answers[::-1] * 3)
    compare((), ())
    # Include sizes outside the synthetic stock range and repeated dimensions.
    sizes = (b"1x1x1", b"9999x9999x9999", b"61x19x61", b"19x61x19")
    rows = tuple(b"%014d %s" % (i + 1, s) for i, s in enumerate(sizes))
    compare(rows, tuple(map(reference, sizes)))


def generated(seed):
    pool = application.make(seed, 8192, 8192)
    canonical = tuple(map(application.prepare, pool))
    assert len(set(canonical)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 256),
                 (8192, 127), (8192, 8192)):
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == n == len(set(rows))
        assert rows == application.make(seed, n, k)
        assert len({row[:14] for row in rows}) == n
        prepared = tuple(map(application.prepare, rows))
        assert len(set(prepared)) == k
        for i, (item, size) in enumerate(zip(rows, prepared)):
            printable(item)
            printable(size)
            serial, suffix = item.split(b" ")
            assert len(serial) == 14 and serial.isdigit()
            assert size == suffix == canonical[i % k]
        compare(rows)
    compare(pool[1::2] + pool[::2])
    examples = pool[::31]
    compare(examples, tuple(map(reference, canonical[::31])))
    return application.make(seed, 363, 41)


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60 and "|" not in title
    assert title.isascii() and title.isprintable()
    hand()
    a, b = generated(1), generated(2)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    compare(a + b[::-1] + a[::7])
    compare(tuple(row for pair in zip(a, b) for row in pair))
    compare(a[:1] * 37)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    main()

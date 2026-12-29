"""Check cut-list generation, exact rounding and first-request formatting."""

from fractions import Fraction

import application


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def printable(value, kind):
    if type(value) is not kind or not 1 <= len(value) <= 120:
        return False
    if kind is bytes:
        return all(32 <= c <= 126 for c in value)
    return value.isascii() and value.isprintable()


def reference_side(mm):
    inches = Fraction(10 * mm, 254)
    rounded = Fraction(round(inches * 16), 16)
    whole, remainder = divmod(rounded, 1)
    if whole and remainder:
        return f"{whole} {remainder}"
    return str(rounded)


def reference(row):
    size, piece = row.split(b",")
    w, h = size.removesuffix(b" mm").split(b"x")
    require(piece and size.endswith(b" mm"), "record layout")
    require(len(w) == len(h) == 4 and w.isdigit() and h.isdigit(), "dimensions")
    return f"{reference_side(int(w))} x {reference_side(int(h))} in"


def compare(rows, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, rows)))
    batch = application.fast(rows)
    require(type(batch) is tuple, "batch container")
    require(all(printable(x, str) for x in direct), "direct result type or size")
    require(all(printable(x, str) for x in batch), "batch result type or size")
    require(batch == direct, "batch order or values")
    if expected is not None:
        require(direct == expected, "independent answer")


def hand():
    cases = (
        (b"0300x0450 mm,JOB1-P0001", "11 13/16 x 17 11/16 in"),
        (b"0254x0508 mm,JOB1-P0002", "10 x 20 in"),
        (b"0038x0013 mm,JOB1-P0003", "1 1/2 x 1/2 in"),
        (b"0001x9999 mm,JOB2-P0001", "1/16 x 393 11/16 in"),
        (b"0508x0254 mm,JOB2-P0002", "20 x 10 in"),
        (b"0025x0025 mm,JOB2-P0003", "1 x 1 in"),
    )
    rows, labels = zip(*cases)
    require(application.prepare(rows[0]) == "0300x0450 mm", "metric caption")
    compare(rows, labels)
    compare(rows[::-1] + rows, labels[::-1] + labels)
    compare((rows[0],) * 37, (labels[0],) * 37)
    # Exercise every possible remainder of the conversion denominator.
    edges = tuple(b"%04dx%04d mm,JOB1-P%04d" % (m, 10000 - m, m) for m in range(1, 128))
    compare(edges, tuple(map(reference, edges)))


def generated(seed):
    catalog = None
    for n, k in ((8192, 8192), (8192, 127), (129, 17), (32, 1), (1, 1),
                 (0, 0), (81, 7), (257, 256), (513, 257)):
        rows = application.make(seed, n, k)
        require(type(rows) is tuple and len(rows) == n, "raw shape")
        require(rows == application.make(seed, n, k), "determinism")
        require(all(printable(row, bytes) for row in rows), "raw type or size")
        require(len(set(rows)) == n, "raw uniqueness")

        sizes = tuple(map(application.prepare, rows))
        require(all(printable(size, str) for size in sizes), "prepared type or size")
        require(len(set(sizes)) == k, "number of distinct sizes")
        require(all(size.encode("ascii") == row.split(b",")[0]
                    for size, row in zip(sizes, rows)), "size extraction")
        if catalog is None:
            catalog, full = sizes, rows
            answers = tuple(map(reference, rows))
        require(all(size == catalog[i % k] for i, size in enumerate(sizes)), "residue")
        compare(rows, tuple(answers[i % k] for i in range(n)))
    return full


def main():
    title = application.label()
    require(printable(title, str) and len(title) <= 60 and "|" not in title, "label")
    hand()
    a, b = generated(1), generated(2)
    require(a != b and application.prepare(a[0]) != application.prepare(b[0]), "seed variation")
    compare(a[1::2] + a[::2])
    compare(b[::-1])
    mixed = a[::17] + b[::11] + a[::17]
    compare(mixed[::-1] + mixed)
    compare((), ())
    print("ok")


if __name__ == "__main__":
    main()

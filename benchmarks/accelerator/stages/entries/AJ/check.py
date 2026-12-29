"""Verify parcel labels against a rotation search and a separate tariff calculation."""

from itertools import permutations

import application as app


def printable(value):
    return type(value) is bytes and 1 <= len(value) <= 120 and all(
        32 <= char <= 126 for char in value)


def independent(request):
    size, mass, destination = request.split(b"/")
    a, b, c = map(int, size.split(b"x"))
    assert 0 < min(a, b, c) and 0 < int(mass) and 1 <= int(destination) <= 4
    # Check all physical orientations instead of ordering the edges.
    for limits, name, fee in (
        ((350, 250, 25), "FLAT", 0),
        ((450, 300, 160), "PACK", 75),
        ((600, 400, 350), "CARTON", 150),
    ):
        if any(x <= limits[0] and y <= limits[1] and z <= limits[2]
               for x, y, z in permutations((a, b, c))):
            break
    else:
        name, fee = "LARGE", 350

    # Convert volume to whole grams first, then round the heavier weight.
    volume_grams = -(-(a * b * c) // 5000)
    steps = -(-max(volume_grams, int(mass)) // 500)
    zone = int(destination)
    base, increment = ((290, 35), (330, 40), (370, 45), (410, 50))[zone - 1]
    total = base + steps * increment + fee
    dollars, cents = divmod(total, 100)
    return f"Z{zone} {name} {steps / 2:.1f} kg ${dollars}.{cents:02d}".encode("ascii")


def check_batch(rows, expected=None):
    reference = tuple(map(app.finish, map(app.prepare, rows)))
    actual = app.fast(rows)
    assert type(actual) is tuple and actual == reference
    assert all(map(printable, actual)) and all(map(printable, reference))
    if expected is not None:
        assert actual == expected


def examples():
    pairs = (
        (b"350x250x025/00500/1", b"Z1 FLAT 0.5 kg $3.25"),
        (b"200x120x030/00500/1", b"Z1 PACK 0.5 kg $4.00"),
        (b"025x250x350/00501/1", b"Z1 FLAT 1.0 kg $3.60"),
        (b"250x200x050/00100/3", b"Z3 PACK 0.5 kg $4.90"),
        (b"250x200x051/00100/3", b"Z3 PACK 1.0 kg $5.35"),
        (b"300x220x040/00625/2", b"Z2 PACK 1.0 kg $4.85"),
        (b"310x220x045/00626/2", b"Z2 PACK 1.0 kg $4.85"),
        (b"450x300x160/00101/4", b"Z4 PACK 4.5 kg $9.35"),
        (b"600x400x350/00001/4", b"Z4 CARTON 17.0 kg $22.60"),
        (b"601x100x100/00500/2", b"Z2 LARGE 1.5 kg $8.00"),
    )
    requests, expected = zip(*pairs)
    rows = tuple(b"0000000001-%04d " % (i + 1) + value for i, value in enumerate(requests))
    assert tuple(map(app.prepare, rows)) == requests
    assert tuple(map(independent, requests)) == expected
    check_batch(rows, expected)
    check_batch(rows[::-1] + rows * 5, expected[::-1] + expected * 5)
    check_batch((), ())


def boundaries():
    requests = []
    for limit in ((350, 250, 25), (450, 300, 160), (600, 400, 350)):
        for edge in range(3):
            for change in (-1, 0, 1):
                dimensions = list(limit)
                dimensions[edge] += change
                for sides in permutations(dimensions):
                    box = b"%03dx%03dx%03d" % sides
                    for mass in (499, 500, 501, 17000, 17001):
                        requests.append(box + b"/%05d/2" % mass)
    rows = tuple(b"0000000002-%04d " % (i + 1) + value for i, value in enumerate(requests))
    check_batch(rows, tuple(map(independent, requests)))


def generated(seed):
    full = app.make(seed, 8192, 8192)
    pool = tuple(map(app.prepare, full))
    labels = tuple(map(independent, pool))
    for n, k in ((0, 0), (1, 1), (32, 1), (31, 29), (129, 17), (257, 64),
                 (4097, 4096), (8192, 127), (8192, 8192)):
        rows = app.make(seed, n, k)
        assert type(rows) is tuple and rows == app.make(seed, n, k)
        assert len(rows) == len(set(rows)) == n and all(map(printable, rows))
        requests = tuple(map(app.prepare, rows))
        assert all(map(printable, requests)) and len(set(requests)) == k
        assert all(len(row) == 35 and len(value) == 19 for row, value in zip(rows, requests))
        assert requests == tuple(row.split(b" ", 1)[1] for row in rows)
        assert requests == tuple(pool[i % k] for i in range(n))
        expected = tuple(labels[i % k] for i in range(n))
        check_batch(rows, expected)
        check_batch(rows[1::2] + rows[::2], expected[1::2] + expected[::2])
    return full


def check():
    label = app.label()
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 60 and "|" not in label
    examples()
    boundaries()
    first, second = generated(1), generated(2)
    assert first != second and app.prepare(first[0]) != app.prepare(second[0])
    mixed = second[::7] + first[::-5] + second[::7] + first[:1] * 73
    check_batch(mixed)
    check_batch(mixed[::-1])
    examples()


if __name__ == "__main__":
    check()
    print("Parcel label checks passed.")

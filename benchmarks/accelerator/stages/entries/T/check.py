"""Independent checks of the grid arithmetic and complete ordered replies."""

import application


def text(value, limit=120):
    assert type(value) is str and value.isascii() and value.isprintable()
    assert 1 <= len(value) <= limit


def reference(point):
    # Parse both complete coordinates as centimetres, without float rounding.
    text(point)
    x, y = point.split(",")
    for value in (x, y):
        assert len(value) == 7 and value[4] == "."
        assert value[:4].isdigit() and value[5:].isdigit()
    easting = int(x.replace(".", "")) // 10000
    northing = int(y.replace(".", "")) // 10000
    key = easting * 100 + northing
    low_x, low_y = easting * 100, northing * 100
    label = "E [%d, %d) m / N [%d, %d) m" % (low_x, low_x + 100, low_y, low_y + 100)
    return key, label


def compare(points):
    result = application.fast(points)
    assert type(result) is tuple and len(result) == len(points)
    assert result == tuple(map(application.finish, map(application.prepare, points)))
    for value in result:
        text(value)
    return result


def examples():
    cases = (
        ("0000.00,0000.00", 0, "E [0, 100) m / N [0, 100) m"),
        ("0099.99,9900.00", 99, "E [0, 100) m / N [9900, 10000) m"),
        ("0713.45,1200.80", 712, "E [700, 800) m / N [1200, 1300) m"),
        ("0799.99,1299.99", 712, "E [700, 800) m / N [1200, 1300) m"),
        ("0800.00,1300.00", 813, "E [800, 900) m / N [1300, 1400) m"),
        ("9999.99,9999.99", 9999, "E [9900, 10000) m / N [9900, 10000) m"),
    )
    for point, key, label in cases:
        assert reference(point) == (key, label)
        assert application.prepare(point) == key and application.finish(key) == label
    points = tuple(point for point, _, _ in cases)
    labels = tuple(label for _, _, label in cases)
    assert compare(points) == labels
    assert compare(points[::-1] * 3) == labels[::-1] * 3
    assert compare(()) == ()


def generated(seed):
    all_points = application.make(seed, 8192, 8192)
    groups = tuple(reference(point)[0] for point in all_points)
    assert len(set(groups)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (250, 249),
                 (8192, 127), (8192, 8192), (8192, 1), (8192, 8191)):
        points = application.make(seed, n, k)
        assert type(points) is tuple and len(points) == len(set(points)) == n
        assert points == application.make(seed, n, k)
        labels = compare(points)
        seen = set()
        for i, point in enumerate(points):
            key, expected = reference(point)
            value = application.prepare(point)
            assert type(value) is int and 0 <= value <= 10**15
            assert value == key == groups[i % k]
            seen.add(value)
            text(application.finish(value))
            assert labels[i] == expected
        assert len(seen) == k
        assert compare(points[1::2] + points[::2]) == labels[1::2] + labels[::2]
    return all_points


def full_grid():
    # Exercise each axis pairing at an exact west edge and just below a north edge.
    for start in (0, 50):
        points = tuple(f"{x:02d}00.00,{y:02d}99.99"
                       for y in range(start, start + 50) for x in range(100))
        assert compare(points) == tuple(reference(p)[1] for p in points)


def main():
    label = application.label()
    text(label, 60)
    assert "|" not in label
    examples()
    first, second = generated(1), generated(2)
    assert first != second
    mixed = first[::3] + second[::-5] + first[1:12] * 7
    compare(mixed)
    compare(mixed[::-1])
    full_grid()


if __name__ == "__main__":
    main()

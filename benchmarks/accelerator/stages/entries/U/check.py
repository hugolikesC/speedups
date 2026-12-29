"""Check the complete grid and the distinct-point generation contract."""

import application


def reference(point):
    x, y = point.split(b",")
    assert len(x) == len(y) == 5 and x.isdigit() and y.isdigit()
    col = int(x) // 1000
    row = int(y) // 1000
    letters = ""
    index = col + 1
    while index:
        index, digit = divmod(index - 1, 26)
        letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[digit] + letters
    return row * 100 + col, letters + str(row + 1)


def compare(points):
    expected = tuple(map(application.finish, map(application.prepare, points)))
    actual = application.fast(points)
    assert type(actual) is tuple and len(actual) == len(points)
    assert all(type(value) is str for value in actual)
    assert actual == expected
    return expected


def hand_cases():
    examples = (
        (b"00000,00000", 0, "A1"),
        (b"00999,00999", 0, "A1"),
        (b"01000,01000", 101, "B2"),
        (b"25999,02999", 225, "Z3"),
        (b"26350,03720", 326, "AA4"),
        (b"51999,99999", 9951, "AZ100"),
        (b"52000,00001", 52, "BA1"),
        (b"77999,00999", 77, "BZ1"),
        (b"78000,00000", 78, "CA1"),
        (b"99999,99999", 9999, "CV100"),
    )
    for point, section, label in examples:
        assert application.prepare(point) == section
        assert application.finish(section) == label
    assert compare(tuple(row[0] for row in examples)) == tuple(row[2] for row in examples)
    assert compare(()) == ()


def full_grid():
    # The near and far boundaries of each column and row have the same label.
    for offset in (0, 999):
        points = tuple(b"%05d,%05d" % (x + offset, y + offset)
                       for y in range(0, 100000, 1000) for x in range(0, 100000, 1000))
        for section, (point, label) in enumerate(zip(points, compare(points))):
            assert application.prepare(point) == section
            assert reference(point) == (section, label)


def generated(seed):
    pool = application.make(seed, 8192, 8192)
    baseline = tuple(map(application.prepare, pool))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (130, 17),
                 (101, 100), (8192, 1), (8192, 127), (8192, 8192)):
        points = application.make(seed, n, k)
        assert type(points) is tuple and len(points) == len(set(points)) == n
        assert application.make(seed, n, k) == points
        sections = tuple(map(application.prepare, points))
        assert len(set(sections)) == k
        labels = compare(points)
        for i, (point, section, label) in enumerate(zip(points, sections, labels)):
            assert type(point) is bytes and len(point) == 11
            assert all(32 <= byte <= 126 for byte in point)
            assert type(section) is int and 0 <= section <= 9999
            assert section == baseline[i % k]
            assert type(label) is str and 1 <= len(label) <= 120
            assert label.isascii() and label.isprintable()
            assert reference(point) == (section, label)
        compare(points[1::2] + points[::2])
    return pool


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    hand_cases()
    full_grid()
    first, second = generated(1), generated(2)
    assert first != second and first[0] != second[0]
    mixed = second[::3] + first[::-4] + second[14:61] * 3
    compare(mixed)
    compare(mixed[::-1])
    compare((first[0],) * 8192)


if __name__ == "__main__":
    main()

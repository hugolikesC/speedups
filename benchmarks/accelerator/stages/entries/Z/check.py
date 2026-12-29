"""Check the section keys and their drawing windows against interval bisection."""

import application


def window(section):
    west = north = 0
    east = south = 16777216
    for quadrant in section:
        x, y = (west + east) // 2, (north + south) // 2
        if quadrant in "13":
            west = x
        else:
            east = x
        if quadrant in "23":
            north = y
        else:
            south = y
    return f"{west} {north} {east - west} {south - north}"


def check_batch(rows):
    paths = tuple(map(application.prepare, rows))
    expected = tuple(map(application.finish, paths))
    actual = application.fast(rows)
    assert type(actual) is tuple and actual == expected
    for row, path, box, result in zip(rows, paths, expected, actual, strict=True):
        assert type(row) is str and row.isascii() and row.isprintable()
        assert 1 <= len(row) <= 120
        address, tag = row.split("@")
        assert len(address) == 24 and all(c in "0123" for c in address)
        assert len(tag) == 2 and tag.isdigit() and 1 <= int(tag) <= 24
        section = address[:int(tag)]
        assert type(path) is bytes and path == section.encode("ascii")
        assert type(box) is type(result) is str and box == window(section)
        assert box.isascii() and box.isprintable() and 1 <= len(box) <= 120
    return paths, expected


def hand():
    # 123 follows the upper right, lower left, then lower right quadrants.
    # Its column is 5 and its row is 3 in an eight-by-eight partition.
    examples = (
        ("0" * 24 + "@01", b"0", "0 0 8388608 8388608"),
        ("1" * 24 + "@01", b"1", "8388608 0 8388608 8388608"),
        ("2" * 24 + "@01", b"2", "0 8388608 8388608 8388608"),
        ("123" + "0" * 21 + "@03", b"123", "10485760 6291456 2097152 2097152"),
        ("123" + "3" * 21 + "@03", b"123", "10485760 6291456 2097152 2097152"),
        ("0" * 21 + "123@24", b"0" * 21 + b"123", "5 3 1 1"),
        ("3" * 24 + "@24", b"3" * 24, "16777215 16777215 1 1"),
    )
    rows, paths, boxes = zip(*examples)
    assert check_batch(rows) == (paths, boxes)
    all_levels = tuple(address + f"@{level:02d}" for level in range(1, 25)
                       for address in ("0" * 24, "3" * 24, "1203" * 6, "3012" * 6))
    check_batch(all_levels)


def generated(seed):
    sizes = ((8192, 8192), (8192, 127), (8192, 1), (129, 17), (32, 1), (1, 1), (0, 0),
             (47, 31), (257, 256), (103, 9))
    pool = None
    for n, k in sizes:
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert len({row[:24] for row in rows}) == n
        assert rows == application.make(seed, n, k)
        paths, boxes = check_batch(rows)
        assert len(set(paths)) == k
        if pool is None:
            pool = paths
        assert all(key == pool[i % k] for i, key in enumerate(paths))
        permuted = rows[1::2] + rows[::2]
        assert application.fast(permuted) == boxes[1::2] + boxes[::2]
    return application.make(seed, 173, 19)


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and all(c.isalnum() or c == " " for c in label)
    hand()
    first, second = generated(1), generated(2)
    assert first != second
    mixed = first[::-1] + second + first + second[::5]
    check_batch(mixed)
    check_batch(mixed[::-1])
    check_batch((first[0],) * 10)
    check_batch(())


if __name__ == "__main__":
    main()

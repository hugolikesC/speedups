"""Check quadtree labels against the image rectangles they describe."""

import application as app


def check_points(points):
    cells = tuple(map(app.prepare, points))
    direct = tuple(map(app.finish, cells))
    answer = app.fast(points)
    assert type(answer) is tuple and answer == direct
    assert all(type(path) is str for path in direct)
    for point, cell, path in zip(points, cells, answer):
        assert type(point) is str and point.isascii() and point.isprintable()
        assert len(point) == 15 and point[7] == ","
        xs, ys = point.split(",")
        assert xs.isdigit() and ys.isdigit()
        x, y = int(xs), int(ys)
        assert type(cell) is int and 0 <= cell < 16777216
        assert type(path) is str and len(path) == 12

        # Follow the path geometrically, without extracting bits of the cell.
        left = top = 0
        width = 1048576
        for digit in path:
            assert digit in "0123"
            width //= 2
            if digit in "13":
                left += width
            if digit in "23":
                top += width
        assert left <= x < left + width and top <= y < top + width
        assert cell == (top // width) * 4096 + left // width
    return cells, answer


def hand_examples():
    known = (
        ("0000000,0000000", 0, "000000000000"),
        ("0000255,0000255", 0, "000000000000"),
        ("0000256,0000512", 8193, "000000000021"),
        ("0000512,0000256", 4098, "000000000012"),
        ("0524288,0000000", 2048, "100000000000"),
        ("0000000,0524288", 8388608, "200000000000"),
        ("1048575,0000000", 4095, "111111111111"),
        ("0000000,1048575", 16773120, "222222222222"),
        ("1048575,1048575", 16777215, "333333333333"),
    )
    points, cells, paths = zip(*known)
    assert check_points(points) == (cells, paths)
    assert check_points(points[::-1] * 3) == (cells[::-1] * 3, paths[::-1] * 3)
    assert check_points(()) == ((), ())

    # Exercise every possible four-level fragment at all three depths.
    isolated = tuple(f"{col * span + 255:07d},{row * span:07d}"
                     for span in (256, 4096, 65536)
                     for col in range(16) for row in range(16))
    check_points(isolated)


def check_seed(seed):
    pool = tuple(map(app.prepare, app.make(seed, 8192, 8192)))
    assert len(set(pool)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 256),
                 (4097, 33), (8192, 1), (8192, 127), (8192, 8191), (8192, 8192)):
        points = app.make(seed, n, k)
        assert type(points) is tuple and len(points) == len(set(points)) == n
        assert points == app.make(seed, n, k)
        cells, labels = check_points(points)
        assert len(set(cells)) == len(set(labels)) == k
        assert cells == tuple(pool[i % k] for i in range(n))
        if n == 8192:
            order = tuple((157 * i + 31) % n for i in range(n))
            permuted = tuple(points[i] for i in order)
            assert check_points(permuted)[1] == tuple(labels[i] for i in order)


def main():
    name = app.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    hand_examples()
    check_seed(1)
    check_seed(2)
    a = app.make(1, 317, 71)
    b = app.make(2, 317, 71)
    assert a != b
    mixed = tuple(x for pair in zip(a, b[::-1]) for x in pair) + (a[0],) * 11
    saved = check_points(mixed)[1]
    assert check_points(mixed[::-1])[1] == saved[::-1]
    assert app.fast(mixed) == saved
    print("Passed manual, geometric, generation and batch checks")


if __name__ == "__main__":
    main()

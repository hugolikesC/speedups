"""Check pixel coordinates, cell membership and ordered labels."""

import application


def check_batch(items):
    expected = tuple(map(application.finish, map(application.prepare, items)))
    result = application.fast(items)
    assert type(result) is tuple and result == expected
    assert all(type(value) is bytes for value in result)


def hand_cases():
    cases = (
        (b"00000,00000", 0, b"000-000"),
        (b"00099,00099", 0, b"000-000"),
        (b"00100,00099", 1, b"000-001"),
        (b"00099,00100", 1000, b"001-000"),
        (b"01458,20347", 203014, b"203-014"),
        (b"99999,99999", 999999, b"999-999"),
    )
    for point, cell, reference in cases:
        assert application.prepare(point) == cell
        assert application.finish(cell) == reference
    points = tuple(case[0] for case in cases)
    assert application.fast(points) == tuple(case[2] for case in cases)
    check_batch(points[::-1] + points * 2)
    check_batch(())


def generated(seed, n, k, slots):
    points = application.make(seed, n, k)
    assert type(points) is tuple and len(points) == n
    assert len(set(points)) == n and points == application.make(seed, n, k)
    cells = set()
    for i, point in enumerate(points):
        assert type(point) is bytes and len(point) == 11
        x, y = point.split(b",")
        assert len(x) == len(y) == 5 and x.isdigit() and y.isdigit()
        row, column = int(y) // 100, int(x) // 100
        cell = application.prepare(point)
        assert type(cell) is int and cell == row * 1000 + column
        assert slots.setdefault(i % k, cell) == cell
        cells.add(cell)
        reference = application.finish(cell)
        assert type(reference) is bytes
        assert reference == f"{row:03d}-{column:03d}".encode("ascii")
    assert len(cells) == k
    check_batch(points)
    check_batch(points[1::2] + points[::2])
    return points


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    hand_cases()
    first_slots, second_slots = {}, {}
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (310, 49),
                 (8192, 1), (8192, 127), (8192, 8192)):
        first = generated(1, n, k, first_slots)
        second = generated(2, n, k, second_slots)
        if n:
            assert first != second
        check_batch(second[::-1] + first[::3] + second[:5] * 3)


if __name__ == "__main__":
    main()

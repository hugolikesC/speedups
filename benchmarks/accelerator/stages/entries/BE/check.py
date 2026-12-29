"""Check both conversions and the exact marker pool contract."""

import application as app


def _compare(rows):
    expected = tuple(map(app.finish, map(app.prepare, rows)))
    actual = app.fast(rows)
    assert type(actual) is tuple and len(actual) == len(rows) and actual == expected
    assert all(type(value) is str for value in actual)
    return expected


def _verify(rows):
    labels = _compare(rows)
    numbers = []
    for row, text in zip(rows, labels):
        assert type(row) is bytes and 1 <= len(row) <= 120
        assert all(32 <= c <= 126 for c in row)
        digits, comma, marker = row.partition(b",")
        assert len(digits) == 7 and digits.isdigit() and comma and marker
        number = app.prepare(row)
        assert type(number) is int and number == int(digits)
        assert 0 <= number < 2_160_000
        assert type(text) is str and len(text) == 11 and text.isascii()
        parts = text.split(":")
        assert len(parts) == 4 and all(len(s) == 2 and s.isdigit() for s in parts)
        hour, minute, second, frame = map(int, parts)
        assert hour < 24 and minute < 60 and second < 60 and frame < 25
        assert number == 90000 * hour + 1500 * minute + 25 * second + frame
        numbers.append(number)
    return numbers


def _examples():
    examples = (
        (b"0000000,Title", 0, "00:00:00:00"),
        (b"0000024,Fade", 24, "00:00:00:24"),
        (b"0000025,Scene", 25, "00:00:01:00"),
        (b"0001499,Overlay", 1499, "00:00:59:24"),
        (b"0001500,Cut", 1500, "00:01:00:00"),
        (b"0089999,Out", 89999, "00:59:59:24"),
        (b"0090000,In", 90000, "01:00:00:00"),
        (b"0093079,Note", 93079, "01:02:03:04"),
        (b"0094579,Guide", 94579, "01:03:03:04"),
        (b"0093079,Effect", 93079, "01:02:03:04"),
        (b"2159999,End", 2159999, "23:59:59:24"),
    )
    rows, numbers, labels = zip(*examples)
    assert tuple(_verify(rows)) == numbers
    assert _compare(rows) == labels
    assert sorted(labels) == [app.finish(v) for v in sorted(numbers)]
    _compare(rows[::-1] + rows * 3)
    assert _compare(()) == ()

    # Exercise every minute prefix and every offset within a minute.
    starts = tuple(b"%07d,M%d" % (m * 1500, m) for m in range(1440))
    offsets = tuple(b"%07d,F%d" % (2_158_500 + i, i) for i in range(1500))
    _verify(starts + offsets[::-1])


def _generated(seed):
    basis = app.make(seed, 8192, 8192)
    pool = tuple(map(app.prepare, basis))
    assert len(set(pool)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (33, 32), (129, 17), (257, 19),
                 (1024, 256), (8192, 127), (8192, 8192)):
        rows = app.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == app.make(seed, n, k)
        assert len({row.partition(b",")[2] for row in rows}) == n
        numbers = _verify(rows)
        assert len(set(numbers)) == k
        assert all(value == pool[i % k] for i, value in enumerate(numbers))
        _compare(rows[1::2] + rows[::2][::-1])
    return basis


def main():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert "|" not in name and all(32 <= ord(c) <= 126 for c in name)
    _examples()
    left, right = _generated(1), _generated(2)
    assert left != right and app.prepare(left[0]) != app.prepare(right[0])
    mixed = tuple(row for pair in zip(left[::5], right[::-5]) for row in pair)
    _compare(mixed + mixed[::-1] + left[:100])
    _compare((left[0], right[0], left[0]) * 50)
    _compare(left)
    print("PASS marker generation, exact types, timecodes and ordered batches")


if __name__ == "__main__":
    main()

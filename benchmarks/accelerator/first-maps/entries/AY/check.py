"""Independent slot checks and comparisons of entire batches."""

import application


def minute(text):
    hh, mm = text.split(b":")
    assert len(hh) == len(mm) == 2
    assert hh.isdigit() and mm in (b"00", b"15", b"30", b"45")
    return 60 * int(hh) + int(mm)


def enumerate_slots(row):
    morning, afternoon = row.split(b",")
    a, b = map(minute, morning.split(b"-"))
    c, d = map(minute, afternoon.split(b"-"))
    assert 0 <= a < b < c < d <= 1440
    answer = 0
    for slot in range(48):
        start = 30 * slot
        end = start + 30
        if (a <= start and end <= b) or (c <= start and end <= d):
            answer += 2 ** slot
    return answer


def compare(rows):
    expected = tuple(map(application.convert, rows))
    actual = application.fast(rows)
    assert type(actual) is tuple and actual == expected
    assert all(type(x) is int and 0 <= x < 2**62 for x in actual)
    assert all(type(x) is int for x in expected)


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    # The first row contains only the sessions starting at 10:00 and 14:30.
    examples = (
        (b"09:45-10:30,14:15-15:00", 537919488),
        (b"09:30-10:30,14:00-15:00", 806879232),
        (b"09:15-10:45,14:15-15:15", 538443776),
        (b"06:00-12:15,12:30-18:45", sum(2**i for i in (*range(12, 24), *range(25, 37)))),
    )
    for row, wanted in examples:
        assert enumerate_slots(row) == application.convert(row) == wanted
        assert application.fast((row,)) == (wanted,)
    compare(tuple(row for row, _ in examples))
    compare(())

    large = []
    for seed in (1, 2):
        for n in (0, 1, 2, 8, 15, 16, 17, 127, 8192):
            rows = application.unique(seed, n)
            assert type(rows) is tuple and len(rows) == len(set(rows)) == n
            assert rows == application.unique(seed, n)
            for row in rows:
                assert type(row) is bytes and len(row) == 23
                assert all(32 <= byte <= 126 for byte in row)
                assert enumerate_slots(row) == application.convert(row)
            compare(rows)
            if n == 8192:
                large.append(rows)
    left, right = large
    assert left != right
    compare(left[1::2] + left[::2])
    compare((right[3],) * 128)
    compare((left[0], left[1], left[0]))
    compare(left[:64] + right[:64] + left[:64][::-1])
    compare(tuple(x for pair in zip(left[:256], right[::32]) for x in pair)[::-1])
    # Repetition away from both probes and repetition only at the middle probe.
    compare((left[0],) + (left[1],) * 11 + (left[2],) + (left[1],) * 11)
    compare((left[0],) + (left[1], left[2]) * 32)


if __name__ == "__main__":
    main()
